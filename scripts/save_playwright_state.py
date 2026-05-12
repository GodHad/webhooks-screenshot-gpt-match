import argparse
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright


async def main() -> None:
    parser = argparse.ArgumentParser(description="Save a logged-in Playwright browser storage state.")
    parser.add_argument("--url", default="https://www.tradingview.com/chart/", help="URL to open before login")
    parser.add_argument("--output", default="storage/tradingview_state.json", help="Storage state output path")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=False)
        context = await browser.new_context(viewport={"width": 1600, "height": 1000})
        page = await context.new_page()
        await page.goto(args.url, wait_until="domcontentloaded")
        print("Log in and set up the chart in the opened browser window.")
        print("Press Enter here when the session is ready to save.")
        await asyncio.to_thread(input)
        await context.storage_state(path=str(output))
        await browser.close()
        print(f"Saved storage state to {output}")


if __name__ == "__main__":
    asyncio.run(main())
