# TradingView Screenshot AI Execution Bot

Backend automation service for receiving TradingView webhook alerts, confirming the chart direction with OpenAI Vision, applying risk rules, and executing matched signals through a broker adapter. Telegram is notification-only; there is no manual approval step.

## Safety Flow

A trade is placed only when all gates pass:

1. TradingView webhook secret is valid.
2. `alert_id` is not a duplicate.
3. A screenshot exists or can be captured.
4. OpenAI returns valid JSON with `BUY`, `SELL`, or `WAIT`.
5. TradingView side matches the AI decision.
6. AI confidence is at or above `MIN_AI_CONFIDENCE`.
7. Risk rules pass.
8. Broker returns a successful order status.

## Setup

```bash
cp .env.example .env
docker compose up --build
```

The API will be available at `http://localhost:8000`.

Run migrations manually if needed:

```bash
alembic upgrade head
```

Run tests:

```bash
python -m pytest -q
```

If you run outside Docker, install Playwright's browser once:

```bash
python -m playwright install chromium
```

For desktop window screenshots on Windows, keep Chrome open with the chart visible.

## Environment Variables

Copy `.env.example` to `.env` and configure:

```env
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/tradingbot
TRADINGVIEW_WEBHOOK_SECRET=change-me
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
BROKER_TYPE=paper
MIN_AI_CONFIDENCE=70
ALLOWED_SYMBOLS=BTCUSDT,ETHUSDT
MAX_TRADES_PER_DAY=5
MAX_DAILY_LOSS_USD=100
COOLDOWN_SECONDS_PER_SYMBOL=900
DEFAULT_POSITION_SIZE=0.001
REQUIRE_STOP_LOSS=true
REQUIRE_TAKE_PROFIT=false
SCREENSHOT_DIR=screenshots
SCREENSHOT_PROVIDER=window
WINDOW_TITLE_KEYWORD=TradingView
WINDOW_CAPTURE_FOREGROUND=true
WINDOW_CAPTURE_DELAY_MS=300
WINDOW_CAPTURE_PADDING=0
PLAYWRIGHT_CHART_URL_TEMPLATE=https://www.tradingview.com/chart/?symbol={symbol}
PLAYWRIGHT_HEADLESS=true
PLAYWRIGHT_STORAGE_STATE=
PLAYWRIGHT_WAIT_SELECTOR=canvas
PLAYWRIGHT_WAIT_SECONDS=5
PLAYWRIGHT_VIEWPORT_WIDTH=1600
PLAYWRIGHT_VIEWPORT_HEIGHT=1000
PLAYWRIGHT_SCREENSHOT_FULL_PAGE=false
PLAYWRIGHT_CHART_WHEEL_STEPS=8
PLAYWRIGHT_CHART_WHEEL_DELTA_Y=500
PLAYWRIGHT_CHART_WHEEL_DELAY_MS=250
PLAYWRIGHT_CHART_WHEEL_MODIFIER=Control
```

`BROKER_TYPE` supports `paper`, `binance`, and `alpaca`. Binance and Alpaca adapters are skeletons with TODO markers for the signed order calls.

## Endpoints

### `GET /health`

Returns:

```json
{"status":"ok"}
```

### `POST /webhook/tradingview`

TradingView webhook payload:

```json
{
  "secret": "change-me",
  "symbol": "{{ticker}}",
  "side": "BUY",
  "timeframe": "{{interval}}",
  "price": "{{close}}",
  "strategy": "Pine Strategy",
  "alert_id": "{{ticker}}-{{interval}}-{{time}}-BUY",
  "timestamp": "{{time}}",
  "stop_loss": 64000,
  "take_profit": 67000
}
```

The webhook always captures the screenshot automatically. With the default `SCREENSHOT_PROVIDER=window`, the app finds an already-open desktop window whose title contains `WINDOW_TITLE_KEYWORD`, brings it to the foreground, captures the window rectangle, saves a PNG to `SCREENSHOT_DIR`, and sends that file to OpenAI Vision.

For your local one-symbol setup:

```env
SCREENSHOT_PROVIDER=window
WINDOW_TITLE_KEYWORD=TradingView
WINDOW_CAPTURE_FOREGROUND=true
WINDOW_CAPTURE_DELAY_MS=300
```

Keep the correct TradingView chart open in Chrome. If your window title does not contain `TradingView`, change `WINDOW_TITLE_KEYWORD` to part of the Chrome window title, such as `BTCUSDT`.

The Playwright provider is still available for later server/cloud automation:

```env
SCREENSHOT_PROVIDER=playwright
```

Before saving the screenshot, the app also moves the mouse to the chart canvas and sends wheel events. In TradingView this zooms the chart time scale so more candles/history are visible.

Tune it with:

```env
PLAYWRIGHT_CHART_WHEEL_STEPS=8
PLAYWRIGHT_CHART_WHEEL_DELTA_Y=500
PLAYWRIGHT_CHART_WHEEL_DELAY_MS=250
PLAYWRIGHT_CHART_WHEEL_MODIFIER=Control
```

Set `PLAYWRIGHT_CHART_WHEEL_STEPS=0` to disable chart wheel zooming. If your TradingView settings zoom in instead of out, reverse the sign:

```env
PLAYWRIGHT_CHART_WHEEL_DELTA_Y=-500
```

If your chart does not require holding Control while scrolling, set:

```env
PLAYWRIGHT_CHART_WHEEL_MODIFIER=
```

The URL template supports:

```text
{symbol}
{timeframe}
{interval}
```

Example:

```env
PLAYWRIGHT_CHART_URL_TEMPLATE=https://www.tradingview.com/chart/?symbol={symbol}
```

For logged-in TradingView layouts, create a Playwright storage state file and set:

```env
PLAYWRIGHT_STORAGE_STATE=storage/tradingview_state.json
```

Create that file with:

```bash
python scripts/save_playwright_state.py --url https://www.tradingview.com/chart/ --output storage/tradingview_state.json
```

The script opens Chromium visibly. Log in, load the chart/layout you want, then press Enter in the terminal. Keep the generated file private because it can contain login cookies.

Screenshots are stored as PNG files in `SCREENSHOT_DIR`. The database stores the screenshot path with the signal audit record.

## OpenAI Vision Contract

The service asks OpenAI to return only strict JSON:

```json
{
  "decision": "BUY",
  "confidence": 82,
  "reason": "short explanation",
  "risk_warning": "short warning"
}
```

If OpenAI fails or JSON parsing fails, the app returns a safe `WAIT` decision with confidence `0`, which prevents execution.

## Project Structure

```text
app/
  routers/       FastAPI route handlers
  services/      TradingView, OpenAI, decision, risk, Telegram, screenshot logic
  brokers/       Paper, Binance, Alpaca broker adapters
  repositories/  Database persistence helpers
  utils/         Security, logging, time helpers
tests/           Webhook, decision, and risk tests
```
