"""Call log MongoDB document model."""

from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


class CallLogModel(BaseModel):
    """Represents a voice or fallback chat call stored in MongoDB `call_logs`."""

    id: Optional[str] = None
    user_id: str
    channel: str = "voice"
    transcript: str
    language: str = "ur"
    intent: str
    confidence: float = 0.0
    slots: dict[str, Any] = Field(default_factory=dict)
    reply_text: str
    summary: Optional[str] = None
    booking_id: Optional[str] = None
    audio_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_mongo(cls, doc: dict) -> dict:
        return {
            "id": str(doc["_id"]),
            "user_id": doc.get("user_id", ""),
            "channel": doc.get("channel", "voice"),
            "transcript": doc.get("transcript", ""),
            "language": doc.get("language", "ur"),
            "intent": doc.get("intent", "unknown"),
            "confidence": doc.get("confidence", 0.0),
            "slots": doc.get("slots", {}),
            "reply_text": doc.get("reply_text", ""),
            "summary": doc.get("summary"),
            "booking_id": doc.get("booking_id"),
            "audio_id": doc.get("audio_id"),
            "created_at": doc.get("created_at"),
        }
