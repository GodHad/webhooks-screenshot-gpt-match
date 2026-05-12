from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.config import Settings


class ScreenshotService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def get_path(self, screenshot_id: str) -> str | None:
        matches = list(self.upload_dir.glob(f"{screenshot_id}.*"))
        return str(matches[0]) if matches else None

    async def save_upload(self, file: UploadFile) -> tuple[str, str]:
        suffix = Path(file.filename or "chart.png").suffix or ".png"
        screenshot_id = str(uuid4())
        destination = self.upload_dir / f"{screenshot_id}{suffix}"
        destination.write_bytes(await file.read())
        return screenshot_id, str(destination)

    async def capture_chart(self, symbol: str, timeframe: str) -> str:
        provider = self.settings.screenshot_provider.lower()
        if provider == "playwright":
            return await self._capture_with_playwright(symbol, timeframe)
        if provider == "upload":
            raise NotImplementedError("SCREENSHOT_PROVIDER=upload requires screenshot_id in webhook payload")
        raise NotImplementedError(f"Unsupported SCREENSHOT_PROVIDER: {self.settings.screenshot_provider}")

    async def _capture_with_playwright(self, symbol: str, timeframe: str) -> str:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError("Playwright is not installed. Install requirements and run `playwright install chromium`.") from exc

        screenshot_id = str(uuid4())
        destination = self.upload_dir / f"{screenshot_id}.png"
        url = self._chart_url(symbol, timeframe)
        storage_state = self.settings.playwright_storage_state or None

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=self.settings.playwright_headless)
            context_kwargs = {
                "viewport": {
                    "width": self.settings.playwright_viewport_width,
                    "height": self.settings.playwright_viewport_height,
                }
            }
            if storage_state:
                context_kwargs["storage_state"] = storage_state
            context = await browser.new_context(**context_kwargs)
            page = await context.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                chart_locator = None
                if self.settings.playwright_wait_selector:
                    chart_locator = page.locator(self.settings.playwright_wait_selector).first
                    await chart_locator.wait_for(timeout=60_000)
                if self.settings.playwright_wait_seconds > 0:
                    await page.wait_for_timeout(int(self.settings.playwright_wait_seconds * 1000))
                if chart_locator is not None:
                    await self._zoom_out_chart(page, chart_locator)
                await page.screenshot(path=str(destination), full_page=self.settings.playwright_screenshot_full_page)
            finally:
                await context.close()
                await browser.close()

        return str(destination)

    def _chart_url(self, symbol: str, timeframe: str) -> str:
        return self.settings.playwright_chart_url_template.format(
            symbol=symbol.upper(),
            timeframe=timeframe,
            interval=timeframe,
        )

    async def _zoom_out_chart(self, page, chart_locator) -> None:
        if self.settings.playwright_chart_wheel_steps <= 0:
            return

        box = await chart_locator.bounding_box()
        if not box:
            return

        await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        for _ in range(self.settings.playwright_chart_wheel_steps):
            await page.mouse.wheel(0, self.settings.playwright_chart_wheel_delta_y)
            if self.settings.playwright_chart_wheel_delay_ms > 0:
                await page.wait_for_timeout(self.settings.playwright_chart_wheel_delay_ms)
