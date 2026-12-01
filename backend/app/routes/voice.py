"""Voice endpoints: transcribe, speak, end-to-end voice call, audio playback, call logs."""

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from fastapi.responses import Response

from app.auth import get_current_user
from app.deps import get_voice_service
from app.schemas.prediction import (
    PaginatedCallLogs,
    SpeakRequest,
    TranscribeResponse,
    VoiceCallResponse,
)
from app.services.voice_service import VoiceService, audio_cache
from app.utils.errors import NotFoundError

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    _current_user: dict = Depends(get_current_user),
    voice_service: VoiceService = Depends(get_voice_service),
) -> dict:
    audio_bytes = await file.read()
    return await voice_service.transcribe(audio_bytes, file.filename or "audio.webm", file.content_type)


@router.post("/speak")
async def synthesize_speech(
    payload: SpeakRequest,
    _current_user: dict = Depends(get_current_user),
    voice_service: VoiceService = Depends(get_voice_service),
) -> Response:
    audio_bytes = await voice_service.speak(payload.text, voice_id=payload.voice_id)
    return Response(content=audio_bytes, media_type="audio/mpeg")


@router.post("/call", response_model=VoiceCallResponse)
async def voice_call(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    voice_service: VoiceService = Depends(get_voice_service),
) -> dict:
    audio_bytes = await file.read()
    return await voice_service.process_call(
        current_user=current_user,
        audio_bytes=audio_bytes,
        filename=file.filename or "call.webm",
        content_type=file.content_type,
        background_tasks=background_tasks,
    )


@router.get("/audio/{audio_id}")
async def get_generated_audio(
    audio_id: str,
    _current_user: dict = Depends(get_current_user),
) -> Response:
    clip = audio_cache.get(audio_id)
    if clip is None:
        raise NotFoundError("Generated audio clip not found or expired")
    return Response(content=clip, media_type="audio/mpeg")


@router.get("/calls", response_model=PaginatedCallLogs)
async def list_call_logs(
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    voice_service: VoiceService = Depends(get_voice_service),
) -> dict:
    return await voice_service.list_calls(current_user=current_user, limit=limit, skip=skip)
