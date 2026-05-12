from app.config import Settings
from app.schemas import TradingViewWebhook
from app.utils.security import verify_secret


class TradingViewService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def validate_secret(self, payload: TradingViewWebhook) -> bool:
        return verify_secret(payload.secret, self.settings.tradingview_webhook_secret)

