"""Intent prediction route: POST /predict (protected)."""

from fastapi import APIRouter, Depends

from app.auth import get_current_user
from app.deps import get_intent_service
from app.schemas.prediction import PredictRequest, PredictResponse
from app.services.intent_service import IntentService

router = APIRouter(tags=["predict"])


@router.post("/predict", response_model=PredictResponse)
async def predict_intent_endpoint(
    payload: PredictRequest,
    current_user: dict = Depends(get_current_user),
    intent_service: IntentService = Depends(get_intent_service),
) -> dict:
    return await intent_service.predict(
        current_user=current_user,
        text=payload.text,
        language=payload.language,
        auto_book=payload.auto_book,
    )
