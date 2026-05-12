from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AIDecision, RiskCheck, Signal
from app.schemas import AIDecisionResult, TradingViewWebhook


class SignalRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_alert_id(self, alert_id: str) -> Signal | None:
        result = await self.db.execute(select(Signal).where(Signal.alert_id == alert_id))
        return result.scalar_one_or_none()

    async def create_signal(self, payload: TradingViewWebhook, screenshot_path: str) -> Signal:
        signal = Signal(
            alert_id=payload.alert_id,
            symbol=payload.symbol.upper(),
            side=payload.side.value,
            timeframe=payload.timeframe,
            price=payload.price,
            strategy=payload.strategy,
            tradingview_timestamp=payload.timestamp,
            screenshot_path=screenshot_path,
            raw_payload=payload.model_dump(mode="json"),
        )
        self.db.add(signal)
        await self.db.flush()
        return signal

    async def create_ai_decision(self, signal_id: int, result: AIDecisionResult) -> AIDecision:
        decision = AIDecision(
            signal_id=signal_id,
            decision=result.decision.value,
            confidence=result.confidence,
            reason=result.reason,
            risk_warning=result.risk_warning,
            raw_response=result.raw_response,
        )
        self.db.add(decision)
        await self.db.flush()
        return decision

    async def create_risk_check(self, signal_id: int, passed: bool, reason: str) -> RiskCheck:
        risk_check = RiskCheck(signal_id=signal_id, passed=passed, reason=reason)
        self.db.add(risk_check)
        await self.db.flush()
        return risk_check

