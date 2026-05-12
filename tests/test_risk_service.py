from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.database import Base
from app.models import Trade
from app.repositories.trade_repository import TradeRepository
from app.schemas import Side, TradingViewWebhook
from app.services.risk_service import RiskService
from app.utils.time import utc_now


@pytest.fixture
async def risk_context(tmp_path):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_maker() as session:
        settings = Settings(
            database_url="sqlite+aiosqlite:///:memory:",
            allowed_symbols="BTCUSDT",
            require_stop_loss=True,
            require_take_profit=False,
            cooldown_seconds_per_symbol=900,
        )
        yield settings, session
    await engine.dispose()


def make_payload(**overrides):
    data = {
        "secret": "change-me",
        "symbol": "BTCUSDT",
        "side": Side.BUY,
        "timeframe": "15m",
        "price": 65000.50,
        "strategy": "My Pine Strategy",
        "alert_id": "risk-alert-id",
        "timestamp": "2026-05-11T12:30:00Z",
        "stop_loss": 64000.00,
        "take_profit": None,
    }
    data.update(overrides)
    return TradingViewWebhook(**data)


async def test_symbol_not_allowed_is_rejected(risk_context):
    settings, session = risk_context
    service = RiskService(settings, TradeRepository(session))

    result = await service.check(make_payload(symbol="XRPUSDT"))

    assert result.passed is False
    assert result.reason == "Symbol is not allowed"


async def test_missing_stop_loss_rejected_when_required(risk_context):
    settings, session = risk_context
    service = RiskService(settings, TradeRepository(session))

    result = await service.check(make_payload(stop_loss=None))

    assert result.passed is False
    assert result.reason == "Stop loss is required"


async def test_cooldown_prevents_repeated_trade(risk_context):
    settings, session = risk_context
    session.add(
        Trade(
            signal_id=1,
            symbol="BTCUSDT",
            side="BUY",
            quantity=0.001,
            entry_price=65000,
            broker="paper",
            status="filled",
            broker_response={},
            realized_pnl=0,
            created_at=utc_now() - timedelta(seconds=60),
        )
    )
    await session.commit()
    service = RiskService(settings, TradeRepository(session))

    result = await service.check(make_payload())

    assert result.passed is False
    assert result.reason == "Symbol is within cooldown period"

