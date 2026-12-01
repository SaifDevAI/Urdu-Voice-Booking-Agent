"""Evaluation metrics routes: protected GET /metrics and public ISR GET /metrics/leaderboard."""

from fastapi import APIRouter, Depends, Query

from app.auth import get_current_user
from app.deps import get_metrics_service
from app.schemas.metric import LeaderboardEntry, MetricResponse
from app.services.metrics_service import MetricsService

router = APIRouter(tags=["metrics"])


@router.get("/metrics", response_model=MetricResponse)
async def get_metrics(
    _current_user: dict = Depends(get_current_user),
    metrics_service: MetricsService = Depends(get_metrics_service),
) -> dict:
    return await metrics_service.get_latest_metrics()


@router.get("/metrics/leaderboard", response_model=list[LeaderboardEntry])
async def get_public_leaderboard(
    limit: int = Query(default=20, ge=1, le=50),
    metrics_service: MetricsService = Depends(get_metrics_service),
) -> list[dict]:
    return await metrics_service.get_leaderboard(limit=limit)
