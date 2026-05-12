from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class AIDecisionValue(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    WAIT = "WAIT"


class TradingViewWebhook(BaseModel):
    secret: str
    symbol: str
    side: Side
    timeframe: str
    price: float = Field(gt=0)
    strategy: str
    alert_id: str
    timestamp: datetime
    stop_loss: float | None = None
    take_profit: float | None = None
    screenshot_id: str | None = None


class AIDecisionResult(BaseModel):
    decision: AIDecisionValue
    confidence: float = Field(ge=0, le=100)
    reason: str
    risk_warning: str
    raw_response: dict = Field(default_factory=dict)


class DecisionResult(BaseModel):
    approved_for_execution: bool
    reason: str


class RiskResult(BaseModel):
    passed: bool
    reason: str


class OrderRequest(BaseModel):
    symbol: str
    side: Side
    quantity: float
    entry_price: float
    stop_loss: float | None = None
    take_profit: float | None = None


class OrderResponse(BaseModel):
    broker: str
    order_id: str | None = None
    status: str
    raw_response: dict = Field(default_factory=dict)


class WebhookResponse(BaseModel):
    alert_id: str
    final_decision: str
    reason: str
    ai_decision: AIDecisionResult | None = None
    order: OrderResponse | None = None


class ScreenshotUploadResponse(BaseModel):
    screenshot_id: str
    path: str


class ScreenshotCaptureRequest(BaseModel):
    symbol: str
    timeframe: str


class ScreenshotCaptureResponse(BaseModel):
    path: str
