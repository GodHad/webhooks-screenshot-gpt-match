import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.brokers.base import BaseBroker
from app.config import Settings, get_settings
from app.database import get_db
from app.main_dependencies import (
    get_broker,
    get_decision_service,
    get_openai_vision_service,
    get_screenshot_service,
    get_telegram_service,
    get_tradingview_service,
)
from app.repositories.signal_repository import SignalRepository
from app.repositories.trade_repository import TradeRepository
from app.schemas import OrderRequest, TradingViewWebhook, WebhookResponse
from app.services.decision_service import DecisionService
from app.services.openai_vision_service import OpenAIVisionService
from app.services.risk_service import RiskService
from app.services.screenshot_service import ScreenshotCaptureError, ScreenshotService
from app.services.telegram_service import TelegramService
from app.services.tradingview_service import TradingViewService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhook", tags=["webhooks"])


@router.post("/tradingview", response_model=WebhookResponse)
async def tradingview_webhook(
    payload: TradingViewWebhook,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    tradingview_service: TradingViewService = Depends(get_tradingview_service),
    screenshot_service: ScreenshotService = Depends(get_screenshot_service),
    openai_service: OpenAIVisionService = Depends(get_openai_vision_service),
    decision_service: DecisionService = Depends(get_decision_service),
    telegram_service: TelegramService = Depends(get_telegram_service),
    broker: BaseBroker = Depends(get_broker),
) -> WebhookResponse:
    signal_repo = SignalRepository(db)
    trade_repo = TradeRepository(db)

    if not tradingview_service.validate_secret(payload):
        await telegram_service.send_message("Error: invalid TradingView webhook secret")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook secret")

    if await signal_repo.get_by_alert_id(payload.alert_id):
        await telegram_service.send_message(f"Trade skipped: duplicate alert_id {payload.alert_id}")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate alert_id")

    await telegram_service.send_message(f"Signal received: {payload.symbol.upper()} {payload.side.value} {payload.timeframe}")

    try:
        screenshot_path = await screenshot_service.capture_chart(payload.symbol, payload.timeframe)
        if not screenshot_path:
            raise ValueError("Screenshot is required")

        signal = await signal_repo.create_signal(payload, screenshot_path)

        ai_result = await openai_service.analyze_chart(screenshot_path)
        await signal_repo.create_ai_decision(signal.id, ai_result)
        await telegram_service.send_message(
            f"AI decision: {ai_result.decision.value} confidence {ai_result.confidence:.0f}%"
        )

        decision = decision_service.evaluate_signal(
            tradingview_side=payload.side.value,
            ai_decision=ai_result.decision.value,
            ai_confidence=ai_result.confidence,
            min_confidence=settings.min_ai_confidence,
        )
        if not decision.approved_for_execution:
            await signal_repo.create_risk_check(signal.id, False, decision.reason)
            await db.commit()
            await telegram_service.send_message(f"Trade skipped: {decision.reason}")
            return WebhookResponse(
                alert_id=payload.alert_id,
                final_decision="skipped",
                reason=decision.reason,
                ai_decision=ai_result,
            )

        risk_service = RiskService(settings, trade_repo)
        risk_result = await risk_service.check(payload)
        await signal_repo.create_risk_check(signal.id, risk_result.passed, risk_result.reason)
        if not risk_result.passed:
            await db.commit()
            await telegram_service.send_message(f"Trade skipped: {risk_result.reason}")
            return WebhookResponse(
                alert_id=payload.alert_id,
                final_decision="skipped",
                reason=risk_result.reason,
                ai_decision=ai_result,
            )

        order = OrderRequest(
            symbol=payload.symbol.upper(),
            side=payload.side,
            quantity=settings.default_position_size,
            entry_price=payload.price,
            stop_loss=payload.stop_loss,
            take_profit=payload.take_profit,
        )
        order_response = await broker.place_order(order)
        if order_response.status not in {"filled", "accepted", "submitted"}:
            await db.commit()
            await telegram_service.send_message(f"Error: broker order failed with status {order_response.status}")
            return WebhookResponse(
                alert_id=payload.alert_id,
                final_decision="error",
                reason=f"Broker order failed with status {order_response.status}",
                ai_decision=ai_result,
                order=order_response,
            )

        await trade_repo.create_trade(signal.id, order, order_response)
        await db.commit()
        await telegram_service.send_message(
            f"Trade executed: {order.symbol} {order.side.value} order_id={order_response.order_id}"
        )
        return WebhookResponse(
            alert_id=payload.alert_id,
            final_decision="executed",
            reason="Trade executed",
            ai_decision=ai_result,
            order=order_response,
        )
    except NotImplementedError as exc:
        await db.rollback()
        message = str(exc) or exc.__class__.__name__
        logger.exception("Screenshot provider is not implemented")
        await telegram_service.send_message(f"Error: {message}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message) from exc
    except ScreenshotCaptureError as exc:
        await db.rollback()
        message = str(exc) or exc.__class__.__name__
        await telegram_service.send_message(f"Error: {message}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=message) from exc
    except IntegrityError as exc:
        await db.rollback()
        await telegram_service.send_message(f"Trade skipped: duplicate alert_id {payload.alert_id}")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate alert_id") from exc
    except Exception as exc:
        await db.rollback()
        logger.exception("TradingView webhook processing failed")
        await telegram_service.send_message(f"Error: {exc}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Webhook processing failed") from exc
