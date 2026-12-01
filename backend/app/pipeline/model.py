"""Stage 4 — Model: API-model wrapper (Gemini LLM + ElevenLabs HTTP client) loaded once at startup."""

import json
import math
from typing import Any, Optional

import httpx
from google import genai
from google.genai import types

from app.config import get_settings
from app.pipeline.clean import normalize_urdu_text
from app.pipeline.features import compute_fallback_confidence, load_feature_bundle
from app.utils.errors import ServiceUnavailableError
from app.utils.logger import get_logger

logger = get_logger("pipeline.model")

VALID_INTENTS = ("book", "cancel", "reschedule", "faq", "price", "hours")
VALID_SERVICES = ("cleaning", "haircut", "facial", "dental_checkup", "consultation")

SYSTEM_PROMPT = """You are a polite Urdu-speaking receptionist AI for a clinic & salon in Pakistan.
Understand input written in Urdu script, Roman Urdu, or mixed Urdu-English.

Classify the user's message into EXACTLY ONE intent from:
- book (wants to book an appointment)
- cancel (wants to cancel an appointment)
- reschedule (wants to change date/time of an appointment)
- faq (general question about clinic/salon, walk-ins, doctors, hygiene, parking, etc.)
- price (asks about fees, rates, charges, packages)
- hours (asks about opening/closing timings or days open)

Extract slots if mentioned (otherwise null):
- customer_name: string or null
- phone: string or null
- service: one of ["cleaning", "haircut", "facial", "dental_checkup", "consultation"] or null
- date: YYYY-MM-DD or relative word if no exact date, or null
- time: HH:MM (24-hour) or null

Reply in simple, natural URDU SCRIPT (اردو رسم الخط), NEVER Roman Urdu, so our Urdu TTS reads it clearly.
Return valid JSON matching this schema:
{
  "intent": "...",
  "confidence": 0.0 to 1.0 (honest certainty estimate, or null if unsure),
  "slots": {
    "customer_name": null,
    "phone": null,
    "service": null,
    "date": null,
    "time": null
  },
  "reply_text": "..."
}"""


class ModelRegistry:
    """Singleton wrapper holding startup-loaded Gemini and ElevenLabs clients."""

    def __init__(self) -> None:
        self.gemini_client: Optional[genai.Client] = None
        self.http_client: Optional[httpx.AsyncClient] = None
        self.feature_bundle: Optional[dict] = None
        self.model_version: str = "unconfigured"

    def load(self) -> None:
        """Load API clients and saved feature bundle once at startup."""
        get_settings.cache_clear()
        settings = get_settings()
        self.model_version = settings.gemini_model

        if settings.has_gemini:
            self.gemini_client = genai.Client(api_key=settings.gemini_api_key)
            logger.info("Initialized Gemini client for model '%s'", settings.gemini_model)
        else:
            self.gemini_client = None
            logger.warning("GEMINI_API_KEY not configured; /predict will return 503 until set.")

        if self.http_client is None or self.http_client.is_closed:
            self.http_client = httpx.AsyncClient(timeout=30.0)

        self.feature_bundle = load_feature_bundle()
        logger.info("ModelRegistry loaded (feature_bundle=%s)", self.feature_bundle is not None)

    async def close(self) -> None:
        """Close shared HTTP client on shutdown."""
        if self.http_client is not None and not self.http_client.is_closed:
            await self.http_client.aclose()
        self.gemini_client = None

    def reload(self) -> dict:
        """Reload environment settings and reinitialize API clients without retraining."""
        self.load()
        settings = get_settings()
        return {
            "reloaded": True,
            "model_version": self.model_version,
            "gemini_configured": settings.has_gemini,
            "elevenlabs_configured": settings.has_elevenlabs,
        }

    def _parse_gemini_response(self, response: Any, clean_text: str) -> dict:
        raw_text = (getattr(response, "text", None) or "").strip()
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            parsed = {}

        intent = str(parsed.get("intent", "faq")).lower().strip()
        if intent not in VALID_INTENTS:
            intent = "faq"

        slots = parsed.get("slots") if isinstance(parsed.get("slots"), dict) else {}
        service = slots.get("service")
        if service not in VALID_SERVICES:
            slots["service"] = None

        # Prefer API logprob confidence when provided; otherwise documented fallback score.
        confidence: Optional[float] = None
        confidence_source = "documented_fallback_similarity"

        candidates = getattr(response, "candidates", None) or []
        if candidates:
            avg_logprobs = getattr(candidates[0], "avg_logprobs", None)
            if isinstance(avg_logprobs, (int, float)) and math.isfinite(avg_logprobs):
                confidence = round(max(0.0, min(1.0, math.exp(avg_logprobs))), 4)
                confidence_source = "gemini_avg_logprobs"

        if confidence is None:
            api_conf = parsed.get("confidence")
            if isinstance(api_conf, (int, float)) and 0.0 <= float(api_conf) <= 1.0:
                confidence = round(float(api_conf), 4)
                confidence_source = "gemini_structured_estimate"
            else:
                confidence = compute_fallback_confidence(clean_text, intent, self.feature_bundle)
                confidence_source = "documented_tfidf_similarity"

        reply_text = str(parsed.get("reply_text") or "").strip()
        if not reply_text:
            reply_text = "جی بالکل، براہ کرم اپنی اپائنٹمنٹ کی تفصیلات بتائیں۔"

        return {
            "intent": intent,
            "confidence": confidence,
            "confidence_source": confidence_source,
            "slots": {
                "customer_name": slots.get("customer_name"),
                "phone": slots.get("phone"),
                "service": slots.get("service"),
                "date": slots.get("date"),
                "time": slots.get("time"),
            },
            "reply_text": reply_text,
            "model_version": self.model_version,
        }

    def predict_intent_sync(self, text: str, language: Optional[str] = None) -> dict:
        """Call Google Gemini API synchronously (used by evaluate.py and async wrapper)."""
        settings = get_settings()
        if self.gemini_client is None or not settings.has_gemini:
            raise ServiceUnavailableError(
                "Gemini API is not configured. Set GEMINI_API_KEY in .env."
            )

        clean_text = normalize_urdu_text(text)
        user_prompt = f"Language hint: {language or 'auto'}\nCaller message: {clean_text}"

        response = self.gemini_client.models.generate_content(
            model=settings.gemini_model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )
        return self._parse_gemini_response(response, clean_text)

    async def predict_intent(self, text: str, language: Optional[str] = None) -> dict:
        """Async wrapper around Gemini intent prediction."""
        import asyncio

        return await asyncio.to_thread(self.predict_intent_sync, text, language)

    def summarize_call_sync(self, transcript: str, intent: str, reply_text: str) -> str:
        """Generate a short post-call summary using Gemini (non-blocking via BackgroundTask)."""
        settings = get_settings()
        if self.gemini_client is None or not settings.has_gemini:
            return f"Intent: {intent}. Caller said: {transcript[:120]}"
        prompt = (
            "Summarize this Pakistani clinic/salon call in 1 concise English sentence "
            "and 1 concise Urdu sentence:\n"
            f"Caller: {transcript}\nIntent: {intent}\nAgent Reply: {reply_text}"
        )
        response = self.gemini_client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.2),
        )
        return (getattr(response, "text", None) or "").strip() or f"Intent: {intent}"


model_registry = ModelRegistry()
