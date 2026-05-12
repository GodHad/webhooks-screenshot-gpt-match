import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def str_to_bool(value: str) -> bool:
    return value.lower() in {"1", "true", "yes", "on"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture a chart screenshot with Playwright.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--headless", default="true")
    parser.add_argument("--storage-state", default="")
    parser.add_argument("--wait-selector", default="canvas")
    parser.add_argument("--wait-seconds", type=float, default=5)
    parser.add_argument("--viewport-width", type=int, default=1600)
    parser.add_argument("--viewport-height", type=int, default=1000)
    parser.add_argument("--full-page", default="false")
    parser.add_argument("--wheel-steps", type=int, default=8)
    parser.add_argument("--wheel-delta-y", type=int, default=500)
    parser.add_argument("--wheel-delay-ms", type=int, default=250)
    parser.add_argument("--wheel-modifier", default="Control")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=str_to_bool(args.headless))
        context_kwargs = {
            "viewport": {
                "width": args.viewport_width,
                "height": args.viewport_height,
            }
        }
        if args.storage_state:
            context_kwargs["storage_state"] = args.storage_state

        context = browser.new_context(**context_kwargs)
        page = context.new_page()
        try:
            page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)
            chart_locator = None
            if args.wait_selector:
                chart_locator = page.locator(args.wait_selector).first
                chart_locator.wait_for(timeout=60_000)
            if args.wait_seconds > 0:
                page.wait_for_timeout(int(args.wait_seconds * 1000))
            if chart_locator is not None and args.wheel_steps > 0:
                box = chart_locator.bounding_box()
                if box:
                    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                    modifier = args.wheel_modifier.strip()
                    try:
                        if modifier:
                            page.keyboard.down(modifier)
                        for _ in range(args.wheel_steps):
                            page.mouse.wheel(0, args.wheel_delta_y)
                            if args.wheel_delay_ms > 0:
                                page.wait_for_timeout(args.wheel_delay_ms)
                    finally:
                        if modifier:
                            page.keyboard.up(modifier)
            page.screenshot(path=str(output), full_page=str_to_bool(args.full_page))
        finally:
            context.close()
            browser.close()

    print(output)


if __name__ == "__main__":
    main()
