"""Prediction log MongoDB document model."""

from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


class PredictionLogModel(BaseModel):
    """Represents a single /predict inference log stored in `prediction_logs`."""

    id: Optional[str] = None
    user_id: str
    input_text: str
    language: Optional[str] = None
    intent: str
    confidence: float
    confidence_source: str = "documented_fallback"
    slots: dict[str, Any] = Field(default_factory=dict)
    model_version: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_mongo(cls, doc: dict) -> dict:
        return {
            "id": str(doc["_id"]),
            "user_id": doc.get("user_id", ""),
            "input_text": doc.get("input_text", ""),
            "language": doc.get("language"),
            "intent": doc.get("intent", ""),
            "confidence": doc.get("confidence", 0.0),
            "confidence_source": doc.get("confidence_source", ""),
            "slots": doc.get("slots", {}),
            "model_version": doc.get("model_version", ""),
            "created_at": doc.get("created_at"),
        }
