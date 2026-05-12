from fastapi import Depends

from app.brokers import broker_factory
from app.brokers.base import BaseBroker
from app.config import Settings, get_settings
from app.services.decision_service import DecisionService
from app.services.openai_vision_service import OpenAIVisionService
from app.services.screenshot_service import ScreenshotService
from app.services.telegram_service import TelegramService
from app.services.tradingview_service import TradingViewService


def get_tradingview_service(settings: Settings = Depends(get_settings)) -> TradingViewService:
    return TradingViewService(settings)


def get_decision_service() -> DecisionService:
    return DecisionService()


def get_openai_vision_service(settings: Settings = Depends(get_settings)) -> OpenAIVisionService:
    return OpenAIVisionService(settings)


def get_telegram_service(settings: Settings = Depends(get_settings)) -> TelegramService:
    return TelegramService(settings)


def get_screenshot_service(settings: Settings = Depends(get_settings)) -> ScreenshotService:
    return ScreenshotService(settings)


def get_broker(settings: Settings = Depends(get_settings)) -> BaseBroker:
    return broker_factory(settings)
