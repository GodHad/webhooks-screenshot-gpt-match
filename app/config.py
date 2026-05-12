from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/tradingbot"
    tradingview_webhook_secret: str = "change-me"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    broker_type: str = "paper"
    min_ai_confidence: float = 70
    allowed_symbols: str = "BTCUSDT,ETHUSDT"
    max_trades_per_day: int = 5
    max_daily_loss_usd: float = 100
    cooldown_seconds_per_symbol: int = 900
    default_position_size: float = 0.001
    require_stop_loss: bool = True
    require_take_profit: bool = False
    screenshot_dir: str = "screenshots"
    screenshot_provider: str = "window"
    window_title_keyword: str = "TradingView"
    window_capture_foreground: bool = True
    window_capture_delay_ms: int = 300
    window_capture_padding: int = 0
    playwright_chart_url_template: str = "https://www.tradingview.com/chart/?symbol={symbol}"
    playwright_headless: bool = True
    playwright_storage_state: str = ""
    playwright_wait_selector: str = "canvas"
    playwright_wait_seconds: float = 5
    playwright_viewport_width: int = 1600
    playwright_viewport_height: int = 1000
    playwright_screenshot_full_page: bool = False
    playwright_chart_wheel_steps: int = 8
    playwright_chart_wheel_delta_y: int = 500
    playwright_chart_wheel_delay_ms: int = 250
    playwright_chart_wheel_modifier: str = "Control"
    binance_api_key: str = ""
    binance_api_secret: str = ""
    alpaca_api_key: str = ""
    alpaca_api_secret: str = ""
    alpaca_base_url: str = "https://paper-api.alpaca.markets"

    @property
    def allowed_symbols_list(self) -> list[str]:
        return [symbol.strip().upper() for symbol in self.allowed_symbols.split(",") if symbol.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
