from collections.abc import AsyncGenerator
import os
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from app.config import Settings, get_settings
from app.database import Base, get_db
from app.main import app
from app.main_dependencies import (
    get_broker,
    get_openai_vision_service,
    get_screenshot_service,
    get_telegram_service,
)
from app.schemas import AIDecisionResult, OrderRequest, OrderResponse


class FakeOpenAIService:
    def __init__(self, decision: str = "BUY", confidence: float = 82):
        self.decision = decision
        self.confidence = confidence

    async def analyze_chart(self, image_path: str) -> AIDecisionResult:
        return AIDecisionResult(
            decision=self.decision,
            confidence=self.confidence,
            reason="fake chart confirmation",
            risk_warning="fake warning",
            raw_response={"fake": True},
        )


class FakeScreenshotService:
    def __init__(self, path: Path):
        self.path = str(path)

    def get_path(self, screenshot_id: str) -> str | None:
        return self.path

    async def capture_chart(self, symbol: str, timeframe: str) -> str:
        return self.path


class FakeTelegramService:
    def __init__(self):
        self.messages: list[str] = []

    async def send_message(self, message: str) -> None:
        self.messages.append(message)


class FakeBroker:
    name = "paper"

    async def place_order(self, order: OrderRequest) -> OrderResponse:
        return OrderResponse(
            broker=self.name,
            order_id="paper-test-order",
            status="filled",
            raw_response={"order": order.model_dump(mode="json")},
        )


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        tradingview_webhook_secret="change-me",
        openai_api_key="test",
        telegram_bot_token="",
        telegram_chat_id="",
        broker_type="paper",
        min_ai_confidence=70,
        allowed_symbols="BTCUSDT,ETHUSDT",
        max_trades_per_day=5,
        max_daily_loss_usd=100,
        cooldown_seconds_per_symbol=900,
        default_position_size=0.001,
        require_stop_loss=True,
        require_take_profit=False,
        upload_dir=str(tmp_path),
    )


@pytest.fixture
async def client(tmp_path: Path, test_settings: Settings) -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_maker() as session:
            yield session

    image = tmp_path / "chart.png"
    image.write_bytes(b"fake-image")

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_openai_vision_service] = lambda: FakeOpenAIService()
    app.dependency_overrides[get_screenshot_service] = lambda: FakeScreenshotService(image)
    app.dependency_overrides[get_telegram_service] = lambda: FakeTelegramService()
    app.dependency_overrides[get_broker] = lambda: FakeBroker()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as async_client:
        yield async_client

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def payload() -> dict:
    return {
        "secret": "change-me",
        "symbol": "BTCUSDT",
        "side": "BUY",
        "timeframe": "15m",
        "price": 65000.50,
        "strategy": "My Pine Strategy",
        "alert_id": "unique-alert-id",
        "timestamp": "2026-05-11T12:30:00Z",
        "stop_loss": 64000.00,
        "take_profit": 67000.00,
    }
