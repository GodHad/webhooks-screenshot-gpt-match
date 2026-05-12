import asyncio
import logging
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from app.config import Settings

logger = logging.getLogger(__name__)


class ScreenshotCaptureError(RuntimeError):
    pass


class ScreenshotService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.screenshot_dir = Path(settings.screenshot_dir)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    async def capture_chart(self, symbol: str, timeframe: str) -> str:
        provider = self.settings.screenshot_provider.lower()
        if provider == "window":
            try:
                return await asyncio.to_thread(self._capture_desktop_window, symbol, timeframe)
            except Exception as exc:
                logger.exception("Desktop window screenshot capture failed")
                message = str(exc) or exc.__class__.__name__
                raise ScreenshotCaptureError(f"Desktop window screenshot capture failed: {message}") from exc
        if provider == "playwright":
            try:
                return await self._capture_with_playwright(symbol, timeframe)
            except Exception as exc:
                logger.exception("Playwright screenshot capture failed")
                message = str(exc) or exc.__class__.__name__
                raise ScreenshotCaptureError(f"Playwright screenshot capture failed: {message}") from exc
        raise NotImplementedError(f"Unsupported SCREENSHOT_PROVIDER: {self.settings.screenshot_provider}")

    def _capture_desktop_window(self, symbol: str, timeframe: str) -> str:
        try:
            import mss
            import mss.tools
            import pygetwindow as gw
        except ImportError as exc:
            raise RuntimeError("Window screenshots require `pygetwindow` and `mss`. Run `pip install -r requirements.txt`.") from exc

        keyword = self.settings.window_title_keyword.strip().lower()
        windows = [window for window in gw.getAllWindows() if keyword and keyword in window.title.lower()]
        if not windows:
            titles = [window.title for window in gw.getAllWindows() if window.title.strip()]
            preview = ", ".join(titles[:8])
            raise RuntimeError(f"No desktop window found containing '{self.settings.window_title_keyword}'. Open the chart window first. Visible windows: {preview}")

        window = windows[0]
        if self.settings.window_capture_foreground:
            if window.isMinimized:
                window.restore()
            window.activate()
            import time

            time.sleep(max(self.settings.window_capture_delay_ms, 0) / 1000)

        padding = max(self.settings.window_capture_padding, 0)
        left = max(window.left + padding, 0)
        top = max(window.top + padding, 0)
        width = max(window.width - padding * 2, 1)
        height = max(window.height - padding * 2, 1)

        screenshot_id = str(uuid4())
        destination = self.screenshot_dir / f"{screenshot_id}.png"
        monitor = {"left": left, "top": top, "width": width, "height": height}
        logger.info(
            "Capturing desktop window screenshot: symbol=%s timeframe=%s title=%s rect=%s",
            symbol,
            timeframe,
            window.title,
            monitor,
        )

        with mss.mss() as screen_capture:
            image = screen_capture.grab(monitor)
            mss.tools.to_png(image.rgb, image.size, output=str(destination))

        logger.info("Saved desktop window screenshot: %s", destination)
        return str(destination)

    async def _capture_with_playwright(self, symbol: str, timeframe: str) -> str:
        return await asyncio.to_thread(self._capture_with_playwright_subprocess, symbol, timeframe)

    def _capture_with_playwright_subprocess(self, symbol: str, timeframe: str) -> str:
        screenshot_id = str(uuid4())
        destination = self.screenshot_dir / f"{screenshot_id}.png"
        url = self._chart_url(symbol, timeframe)
        script = Path(__file__).resolve().parents[2] / "scripts" / "capture_chart.py"
        logger.info("Capturing chart screenshot with Playwright: symbol=%s timeframe=%s url=%s", symbol, timeframe, url)

        command = [
            sys.executable,
            str(script),
            "--url",
            url,
            "--output",
            str(destination),
            "--headless",
            str(self.settings.playwright_headless).lower(),
            "--storage-state",
            self.settings.playwright_storage_state,
            "--wait-selector",
            self.settings.playwright_wait_selector,
            "--wait-seconds",
            str(self.settings.playwright_wait_seconds),
            "--viewport-width",
            str(self.settings.playwright_viewport_width),
            "--viewport-height",
            str(self.settings.playwright_viewport_height),
            "--full-page",
            str(self.settings.playwright_screenshot_full_page).lower(),
            "--wheel-steps",
            str(self.settings.playwright_chart_wheel_steps),
            "--wheel-delta-y",
            str(self.settings.playwright_chart_wheel_delta_y),
            "--wheel-delay-ms",
            str(self.settings.playwright_chart_wheel_delay_ms),
            "--wheel-modifier",
            self.settings.playwright_chart_wheel_modifier,
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "capture helper failed").strip()
            raise RuntimeError(detail)
        if not destination.exists():
            raise RuntimeError("capture helper completed but did not create a screenshot")

        logger.info("Saved chart screenshot: %s", destination)
        return str(destination)

    def _capture_with_playwright_sync(self, symbol: str, timeframe: str) -> str:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError("Playwright is not installed. Install requirements and run `playwright install chromium`.") from exc

        screenshot_id = str(uuid4())
        destination = self.screenshot_dir / f"{screenshot_id}.png"
        url = self._chart_url(symbol, timeframe)
        storage_state = self.settings.playwright_storage_state or None
        logger.info("Capturing chart screenshot with Playwright: symbol=%s timeframe=%s url=%s", symbol, timeframe, url)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=self.settings.playwright_headless)
            context_kwargs = {
                "viewport": {
                    "width": self.settings.playwright_viewport_width,
                    "height": self.settings.playwright_viewport_height,
                }
            }
            if storage_state:
                context_kwargs["storage_state"] = storage_state
            context = browser.new_context(**context_kwargs)
            page = context.new_page()
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                chart_locator = None
                if self.settings.playwright_wait_selector:
                    chart_locator = page.locator(self.settings.playwright_wait_selector).first
                    chart_locator.wait_for(timeout=60_000)
                if self.settings.playwright_wait_seconds > 0:
                    page.wait_for_timeout(int(self.settings.playwright_wait_seconds * 1000))
                if chart_locator is not None:
                    self._zoom_out_chart(page, chart_locator)
                page.screenshot(path=str(destination), full_page=self.settings.playwright_screenshot_full_page)
                logger.info("Saved chart screenshot: %s", destination)
            finally:
                context.close()
                browser.close()

        return str(destination)

    def _chart_url(self, symbol: str, timeframe: str) -> str:
        return self.settings.playwright_chart_url_template.format(
            symbol=symbol.upper(),
            timeframe=timeframe,
            interval=timeframe,
        )

    def _zoom_out_chart(self, page, chart_locator) -> None:
        if self.settings.playwright_chart_wheel_steps <= 0:
            return

        box = chart_locator.bounding_box()
        if not box:
            return

        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        modifier = self.settings.playwright_chart_wheel_modifier.strip()
        try:
            if modifier:
                page.keyboard.down(modifier)
            for _ in range(self.settings.playwright_chart_wheel_steps):
                page.mouse.wheel(0, self.settings.playwright_chart_wheel_delta_y)
                if self.settings.playwright_chart_wheel_delay_ms > 0:
                    page.wait_for_timeout(self.settings.playwright_chart_wheel_delay_ms)
        finally:
            if modifier:
                page.keyboard.up(modifier)
