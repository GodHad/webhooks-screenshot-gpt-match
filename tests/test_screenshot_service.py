from pathlib import Path

from app.config import Settings
from app.services.screenshot_service import ScreenshotService


def test_playwright_chart_url_template_uses_symbol_and_timeframe(tmp_path: Path):
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        upload_dir=str(tmp_path),
        playwright_chart_url_template="https://example.test/chart?symbol={symbol}&interval={timeframe}",
    )
    service = ScreenshotService(settings)

    assert service._chart_url("btcusdt", "15m") == "https://example.test/chart?symbol=BTCUSDT&interval=15m"


class FakeMouse:
    def __init__(self):
        self.moves = []
        self.wheels = []

    async def move(self, x, y):
        self.moves.append((x, y))

    async def wheel(self, delta_x, delta_y):
        self.wheels.append((delta_x, delta_y))


class FakePage:
    def __init__(self):
        self.mouse = FakeMouse()
        self.waits = []

    async def wait_for_timeout(self, milliseconds):
        self.waits.append(milliseconds)


class FakeLocator:
    async def bounding_box(self):
        return {"x": 10, "y": 20, "width": 300, "height": 200}


async def test_zoom_out_chart_applies_configured_wheel_steps(tmp_path: Path):
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        upload_dir=str(tmp_path),
        playwright_chart_wheel_steps=3,
        playwright_chart_wheel_delta_y=700,
        playwright_chart_wheel_delay_ms=100,
    )
    service = ScreenshotService(settings)
    page = FakePage()

    await service._zoom_out_chart(page, FakeLocator())

    assert page.mouse.moves == [(160, 120)]
    assert page.mouse.wheels == [(0, 700), (0, 700), (0, 700)]
    assert page.waits == [100, 100, 100]
