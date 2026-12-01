"""Intent prediction and slot-filling service wrapping model.py and prediction logging."""

from typing import Optional

from app.pipeline.model import model_registry
from app.repositories.prediction_repo import PredictionRepository
from app.services.booking_service import BookingService


class IntentService:
    def __init__(
        self,
        prediction_repo: PredictionRepository,
        booking_service: Optional[BookingService] = None,
    ):
        self.prediction_repo = prediction_repo
        self.booking_service = booking_service

    async def predict(
        self,
        current_user: dict,
        text: str,
        language: Optional[str] = None,
        auto_book: bool = False,
    ) -> dict:
        result = await model_registry.predict_intent(text, language=language)

        await self.prediction_repo.create(
            {
                "user_id": current_user["id"],
                "input_text": text,
                "language": language,
                "intent": result["intent"],
                "confidence": result["confidence"],
                "confidence_source": result["confidence_source"],
                "slots": result["slots"],
                "model_version": result["model_version"],
            }
        )

        booking = None
        if auto_book and self.booking_service is not None:
            booking, override_reply = await self.booking_service.apply_agent_action(
                current_user, result["intent"], result["slots"]
            )
            if override_reply:
                result["reply_text"] = override_reply

        return {
            **result,
            "booking": booking,
        }
