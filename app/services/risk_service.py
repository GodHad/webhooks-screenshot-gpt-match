from app.config import Settings
from app.repositories.trade_repository import TradeRepository
from app.schemas import RiskResult, TradingViewWebhook


class RiskService:
    def __init__(self, settings: Settings, trade_repository: TradeRepository):
        self.settings = settings
        self.trade_repository = trade_repository

    async def check(self, payload: TradingViewWebhook) -> RiskResult:
        symbol = payload.symbol.upper()

        if symbol not in self.settings.allowed_symbols_list:
            return RiskResult(passed=False, reason="Symbol is not allowed")
        if self.settings.require_stop_loss and payload.stop_loss is None:
            return RiskResult(passed=False, reason="Stop loss is required")
        if self.settings.require_take_profit and payload.take_profit is None:
            return RiskResult(passed=False, reason="Take profit is required")
        if await self.trade_repository.within_cooldown(symbol, self.settings.cooldown_seconds_per_symbol):
            return RiskResult(passed=False, reason="Symbol is within cooldown period")
        if await self.trade_repository.count_trades_today() >= self.settings.max_trades_per_day:
            return RiskResult(passed=False, reason="Daily trade limit reached")
        if await self.trade_repository.daily_realized_loss() >= self.settings.max_daily_loss_usd:
            return RiskResult(passed=False, reason="Daily loss limit reached")

        return RiskResult(passed=True, reason="Risk checks passed")

