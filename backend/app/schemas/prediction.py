"""Prediction and voice endpoint request/response schemas."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    language: Optional[Literal["ur", "roman_ur", "mixed_ur_en"]] = None
    auto_book: bool = False

    @field_validator("text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Input text cannot be empty")
        return cleaned


class PredictResponse(BaseModel):
    intent: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    confidence_source: str
    slots: dict[str, Any] = Field(default_factory=dict)
    model_version: str
    reply_text: str = ""
    booking: Optional[dict[str, Any]] = None


class SpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1500)
    voice_id: Optional[str] = None


class TranscribeResponse(BaseModel):
    text: str
    language: str


class VoiceCallResponse(BaseModel):
    call_id: str
    transcript: str
    intent: str
    confidence: float
    slots: dict[str, Any] = Field(default_factory=dict)
    reply_text: str
    audio_url: str
    booking: Optional[dict[str, Any]] = None


class CallLogResponse(BaseModel):
    id: str
    user_id: str
    channel: str
    transcript: str
    language: str
    intent: str
    confidence: float
    slots: dict[str, Any] = Field(default_factory=dict)
    reply_text: str
    summary: Optional[str] = None
    booking_id: Optional[str] = None
    audio_id: Optional[str] = None
    created_at: Optional[datetime] = None


class PaginatedCallLogs(BaseModel):
    items: list[CallLogResponse]
    total: int
    limit: int
    skip: int
