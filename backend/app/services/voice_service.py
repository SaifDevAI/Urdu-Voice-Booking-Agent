"""Voice service wrapping ElevenLabs STT/TTS and end-to-end Urdu voice calls."""

import asyncio
import uuid
from collections import OrderedDict
from typing import Optional

from fastapi import BackgroundTasks

from app.config import get_settings
from app.pipeline.model import model_registry
from app.repositories.call_log_repo import CallLogRepository
from app.services.booking_service import BookingService
from app.services.intent_service import IntentService
from app.utils.errors import BadRequestError, ServiceUnavailableError
from app.utils.logger import get_logger

logger = get_logger("services.voice")

ELEVENLABS_BASE_URL = "https://api.elevenlabs.io/v1"
MAX_CACHED_AUDIO = 100


class AudioCache:
    """Bounded in-memory cache mapping UUID audio_id -> MP3 bytes."""

    def __init__(self, max_items: int = MAX_CACHED_AUDIO) -> None:
        self._store: OrderedDict[str, bytes] = OrderedDict()
        self._max_items = max_items

    def put(self, audio_bytes: bytes) -> str:
        audio_id = str(uuid.uuid4())
        self._store[audio_id] = audio_bytes
        while len(self._store) > self._max_items:
            self._store.popitem(last=False)
        return audio_id

    def get(self, audio_id: str) -> Optional[bytes]:
        return self._store.get(audio_id)


audio_cache = AudioCache()


class VoiceService:
    def __init__(
        self,
        call_log_repo: CallLogRepository,
        intent_service: IntentService,
        booking_service: BookingService,
    ):
        self.call_log_repo = call_log_repo
        self.intent_service = intent_service
        self.booking_service = booking_service

    async def transcribe(
        self, audio_bytes: bytes, filename: str, content_type: Optional[str]
    ) -> dict:
        settings = get_settings()
        if not settings.has_elevenlabs_key_only:
            raise ServiceUnavailableError("voice service not configured (ELEVENLABS_API_KEY missing)")
        if not audio_bytes:
            raise BadRequestError("Uploaded audio file is empty")

        client = model_registry.http_client
        if client is None or client.is_closed:
            model_registry.load()
            client = model_registry.http_client

        headers = {"xi-api-key": settings.elevenlabs_api_key}
        data = {
            "model_id": settings.elevenlabs_stt_model,
            "language_code": settings.elevenlabs_stt_language,
        }
        files = {
            "file": (filename or "audio.webm", audio_bytes, content_type or "audio/webm")
        }

        resp = await client.post(
            f"{ELEVENLABS_BASE_URL}/speech-to-text",
            headers=headers,
            data=data,
            files=files,
        )
        if resp.status_code >= 400:
            logger.error("ElevenLabs STT error (%s): %s", resp.status_code, resp.text)
            raise ServiceUnavailableError("ElevenLabs STT request failed")

        payload = resp.json()
        return {
            "text": (payload.get("text") or "").strip(),
            "language": payload.get("language_code") or settings.elevenlabs_stt_language,
        }

    async def speak(self, text: str, voice_id: Optional[str] = None) -> bytes:
        settings = get_settings()
        target_voice = (voice_id or settings.elevenlabs_voice_id).strip()
        if (
            not settings.has_elevenlabs_key_only
            or not target_voice
            or target_voice.startswith("your-")
        ):
            raise ServiceUnavailableError(
                "voice service not configured (ELEVENLABS_API_KEY / ELEVENLABS_VOICE_ID missing)"
            )

        client = model_registry.http_client
        if client is None or client.is_closed:
            model_registry.load()
            client = model_registry.http_client

        headers = {
            "xi-api-key": settings.elevenlabs_api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        body = {
            "text": text,
            "model_id": settings.elevenlabs_tts_model,
        }
        url = (
            f"{ELEVENLABS_BASE_URL}/text-to-speech/{target_voice}"
            f"?output_format={settings.elevenlabs_output_format}"
        )
        resp = await client.post(url, headers=headers, json=body)
        if resp.status_code >= 400:
            logger.error("ElevenLabs TTS error (%s): %s", resp.status_code, resp.text)
            raise ServiceUnavailableError("ElevenLabs TTS request failed")
        return resp.content

    async def generate_and_save_summary(
        self, call_id: str, transcript: str, intent: str, reply_text: str
    ) -> None:
        """Background task generating and storing post-call summary without blocking response."""
        try:
            summary = await asyncio.to_thread(
                model_registry.summarize_call_sync, transcript, intent, reply_text
            )
            await self.call_log_repo.update_summary(call_id, summary)
        except Exception as exc:
            logger.warning("Background post-call summary failed for %s: %s", call_id, exc)

    async def process_call(
        self,
        current_user: dict,
        audio_bytes: bytes,
        filename: str,
        content_type: Optional[str],
        background_tasks: BackgroundTasks,
    ) -> dict:
        settings = get_settings()
        if not settings.has_elevenlabs or not settings.has_gemini:
            raise ServiceUnavailableError(
                "voice service not configured (requires ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID, and GEMINI_API_KEY)"
            )

        stt_result = await self.transcribe(audio_bytes, filename, content_type)
        transcript = stt_result["text"]
        if not transcript:
            raise BadRequestError("Could not transcribe any speech from the audio clip")

        prediction = await self.intent_service.predict(
            current_user=current_user,
            text=transcript,
            language="ur",
            auto_book=True,
        )

        reply_text = prediction["reply_text"]
        tts_bytes = await self.speak(reply_text)
        audio_id = audio_cache.put(tts_bytes)
        audio_url = f"/voice/audio/{audio_id}"

        booking = prediction.get("booking")
        call_doc = await self.call_log_repo.create(
            {
                "user_id": current_user["id"],
                "channel": "voice",
                "transcript": transcript,
                "language": stt_result["language"],
                "intent": prediction["intent"],
                "confidence": prediction["confidence"],
                "slots": prediction["slots"],
                "reply_text": reply_text,
                "booking_id": booking["id"] if booking else None,
                "audio_id": audio_id,
                "summary": None,
            }
        )

        background_tasks.add_task(
            self.generate_and_save_summary,
            call_doc["id"],
            transcript,
            prediction["intent"],
            reply_text,
        )

        return {
            "call_id": call_doc["id"],
            "transcript": transcript,
            "intent": prediction["intent"],
            "confidence": prediction["confidence"],
            "slots": prediction["slots"],
            "reply_text": reply_text,
            "audio_url": audio_url,
            "booking": booking,
        }

    async def list_calls(
        self, current_user: dict, limit: int = 20, skip: int = 0
    ) -> dict:
        user_filter = (
            None if current_user.get("role") in ("admin", "service") else current_user["id"]
        )
        items, total = await self.call_log_repo.list_calls(
            user_id=user_filter, limit=limit, skip=skip
        )
        return {"items": items, "total": total, "limit": limit, "skip": skip}
