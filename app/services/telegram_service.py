import logging

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class TelegramService:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def send_message(self, message: str) -> None:
        if not self.settings.telegram_bot_token or not self.settings.telegram_chat_id:
            logger.info("Telegram disabled: %s", message)
            return

        url = f"https://api.telegram.org/bot{self.settings.telegram_bot_token}/sendMessage"
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                await client.post(url, json={"chat_id": self.settings.telegram_chat_id, "text": message})
        except Exception:
            logger.exception("Telegram notification failed")

