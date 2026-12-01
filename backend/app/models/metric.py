"""Evaluation metric MongoDB document model."""

from datetime import datetime, timezone
from typing import Any, Optional

from pydantic import BaseModel, Field


class MetricModel(BaseModel):
    """Represents an evaluation snapshot computed by evaluate.py."""

    id: Optional[str] = None
    accuracy: float
    precision: float
    recall: float
    f1: float
    confusion_matrix: dict[str, Any]
    roc_data: Optional[list[dict[str, Any]]] = None
    model_version: str
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    test_size: int
    dataset_source: str = ""

    @classmethod
    def from_mongo(cls, doc: dict) -> dict:
        return {
            "id": str(doc["_id"]),
            "accuracy": doc["accuracy"],
            "precision": doc["precision"],
            "recall": doc["recall"],
            "f1": doc["f1"],
            "confusion_matrix": doc["confusion_matrix"],
            "roc_data": doc.get("roc_data"),
            "model_version": doc["model_version"],
            "evaluated_at": doc["evaluated_at"],
            "test_size": doc["test_size"],
            "dataset_source": doc.get("dataset_source", ""),
        }
