from app.services.decision_service import DecisionService


def test_matching_decision_approves():
    result = DecisionService().evaluate_signal("BUY", "BUY", 82, 70)
    assert result.approved_for_execution is True


def test_wait_skips():
    result = DecisionService().evaluate_signal("BUY", "WAIT", 82, 70)
    assert result.approved_for_execution is False
    assert result.reason == "AI decision is WAIT"


def test_low_confidence_skips():
    result = DecisionService().evaluate_signal("BUY", "BUY", 50, 70)
    assert result.approved_for_execution is False
    assert result.reason == "AI confidence below minimum"


def test_mismatch_skips():
    result = DecisionService().evaluate_signal("BUY", "SELL", 82, 70)
    assert result.approved_for_execution is False
    assert result.reason == "AI decision did not match TradingView side"

