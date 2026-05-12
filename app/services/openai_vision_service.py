import base64
import json
import logging
import mimetypes
from pathlib import Path

from openai import AsyncOpenAI

from app.config import Settings
from app.schemas import AIDecisionResult

logger = logging.getLogger(__name__)

VISION_PROMPT = """You are analyzing a trading chart screenshot. Decide whether the current chart supports BUY, SELL, or WAIT. Consider visible trend, support/resistance, candle structure, momentum, and indicator signals if visible. Return only valid JSON with this exact schema:
{
  "decision": "BUY" | "SELL" | "WAIT",
  "confidence": 0-100,
  "reason": "short explanation",
  "risk_warning": "short warning"
}
Do not include markdown. Do not include extra text."""


class OpenAIVisionService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def analyze_chart(self, image_path: str) -> AIDecisionResult:
        if not self.client:
            return AIDecisionResult(
                decision="WAIT",
                confidence=0,
                reason="OpenAI API key is not configured",
                risk_warning="AI confirmation unavailable",
                raw_response={},
            )

        try:
            path = Path(image_path)
            image_bytes = path.read_bytes()
            mime_type = mimetypes.guess_type(path.name)[0] or "image/png"
            image_url = f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('utf-8')}"

            response = await self.client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": VISION_PROMPT},
                            {"type": "image_url", "image_url": {"url": image_url}},
                        ],
                    }
                ],
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content)
            return AIDecisionResult(
                decision=parsed.get("decision", "WAIT"),
                confidence=float(parsed.get("confidence", 0)),
                reason=str(parsed.get("reason", "")),
                risk_warning=str(parsed.get("risk_warning", "")),
                raw_response=parsed,
            )
        except Exception as exc:
            logger.exception("OpenAI vision analysis failed")
            return AIDecisionResult(
                decision="WAIT",
                confidence=0,
                reason=f"OpenAI JSON parsing or API call failed: {exc}",
                risk_warning="AI confirmation unavailable",
                raw_response={},
            )

