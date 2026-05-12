from app.schemas import DecisionResult


class DecisionService:
    def evaluate_signal(
        self,
        tradingview_side: str,
        ai_decision: str,
        ai_confidence: float,
        min_confidence: float,
    ) -> DecisionResult:
        tradingview_side = tradingview_side.upper()
        ai_decision = ai_decision.upper()

        if ai_decision == "WAIT":
            return DecisionResult(approved_for_execution=False, reason="AI decision is WAIT")
        if ai_confidence < min_confidence:
            return DecisionResult(approved_for_execution=False, reason="AI confidence below minimum")
        if tradingview_side != ai_decision:
            return DecisionResult(approved_for_execution=False, reason="AI decision did not match TradingView side")
        return DecisionResult(approved_for_execution=True, reason="TradingView and AI decisions match")

