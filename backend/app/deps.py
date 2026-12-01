"""FastAPI Depends() dependency wiring for repositories and services."""

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.database import get_database
from app.repositories.booking_repo import BookingRepository
from app.repositories.call_log_repo import CallLogRepository
from app.repositories.metric_repo import MetricRepository
from app.repositories.prediction_repo import PredictionRepository
from app.repositories.user_repo import UserRepository
from app.services.booking_service import BookingService
from app.services.intent_service import IntentService
from app.services.metrics_service import MetricsService
from app.services.voice_service import VoiceService


def get_user_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> UserRepository:
    return UserRepository(db)


def get_booking_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> BookingRepository:
    return BookingRepository(db)


def get_call_log_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> CallLogRepository:
    return CallLogRepository(db)


def get_prediction_repo(
    db: AsyncIOMotorDatabase = Depends(get_database),
) -> PredictionRepository:
    return PredictionRepository(db)


def get_metric_repo(db: AsyncIOMotorDatabase = Depends(get_database)) -> MetricRepository:
    return MetricRepository(db)


def get_booking_service(
    booking_repo: BookingRepository = Depends(get_booking_repo),
) -> BookingService:
    return BookingService(booking_repo)


def get_intent_service(
    prediction_repo: PredictionRepository = Depends(get_prediction_repo),
    booking_service: BookingService = Depends(get_booking_service),
) -> IntentService:
    return IntentService(prediction_repo, booking_service)


def get_voice_service(
    call_log_repo: CallLogRepository = Depends(get_call_log_repo),
    intent_service: IntentService = Depends(get_intent_service),
    booking_service: BookingService = Depends(get_booking_service),
) -> VoiceService:
    return VoiceService(call_log_repo, intent_service, booking_service)


def get_metrics_service(
    metric_repo: MetricRepository = Depends(get_metric_repo),
) -> MetricsService:
    return MetricsService(metric_repo)
