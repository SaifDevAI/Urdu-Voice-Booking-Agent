"""Evaluation metrics and leaderboard response schemas."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class MetricResponse(BaseModel):
    empty: bool = False
    message: Optional[str] = None
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    confusion_matrix: Optional[dict[str, Any]] = None
    roc_data: Optional[list[dict[str, Any]]] = None
    model_version: Optional[str] = None
    evaluated_at: Optional[datetime] = None
    test_size: int = 0
    dataset_source: Optional[str] = None


class LeaderboardEntry(BaseModel):
    model_version: str
    accuracy: float
    precision: float
    recall: float
    f1: float
    test_size: int
    evaluated_at: datetime
