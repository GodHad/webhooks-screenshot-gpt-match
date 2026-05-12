from app.main import app
from app.main_dependencies import get_openai_vision_service
from tests.conftest import FakeOpenAIService


async def test_valid_webhook_with_matching_ai_decision_executes_paper_trade(client, payload):
    response = await client.post("/webhook/tradingview", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["final_decision"] == "executed"
    assert body["order"]["broker"] == "paper"
    assert body["order"]["order_id"] == "paper-test-order"


async def test_mismatched_ai_decision_skips_trade(client, payload):
    app.dependency_overrides[get_openai_vision_service] = lambda: FakeOpenAIService("SELL", 82)

    response = await client.post("/webhook/tradingview", json=payload)

    assert response.status_code == 200
    assert response.json()["final_decision"] == "skipped"
    assert response.json()["reason"] == "AI decision did not match TradingView side"


async def test_low_confidence_skips_trade(client, payload):
    app.dependency_overrides[get_openai_vision_service] = lambda: FakeOpenAIService("BUY", 50)

    response = await client.post("/webhook/tradingview", json=payload)

    assert response.status_code == 200
    assert response.json()["final_decision"] == "skipped"
    assert response.json()["reason"] == "AI confidence below minimum"


async def test_duplicate_alert_id_is_rejected(client, payload):
    first = await client.post("/webhook/tradingview", json=payload)
    second = await client.post("/webhook/tradingview", json=payload)

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["detail"] == "Duplicate alert_id"


async def test_symbol_not_allowed_is_rejected(client, payload):
    payload["symbol"] = "XRPUSDT"

    response = await client.post("/webhook/tradingview", json=payload)

    assert response.status_code == 200
    assert response.json()["final_decision"] == "skipped"
    assert response.json()["reason"] == "Symbol is not allowed"


async def test_cooldown_prevents_repeated_trade(client, payload):
    first = await client.post("/webhook/tradingview", json=payload)
    payload["alert_id"] = "second-alert-id"
    second = await client.post("/webhook/tradingview", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["final_decision"] == "skipped"
    assert second.json()["reason"] == "Symbol is within cooldown period"


async def test_missing_stop_loss_rejected_when_required(client, payload):
    payload["stop_loss"] = None

    response = await client.post("/webhook/tradingview", json=payload)

    assert response.status_code == 200
    assert response.json()["final_decision"] == "skipped"
    assert response.json()["reason"] == "Stop loss is required"

