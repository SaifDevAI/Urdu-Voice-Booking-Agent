"""Metrics service reading stored evaluation reports computed by evaluate.py."""

from app.repositories.metric_repo import MetricRepository


class MetricsService:
    def __init__(self, metric_repo: MetricRepository):
        self.metric_repo = metric_repo

    async def get_latest_metrics(self) -> dict:
        latest = await self.metric_repo.get_latest()
        if not latest:
            return {
                "empty": True,
                "message": "No evaluation metrics stored yet. Run python scripts/run_evaluation.py.",
                "accuracy": None,
                "precision": None,
                "recall": None,
                "f1": None,
                "confusion_matrix": None,
                "roc_data": None,
                "model_version": None,
                "evaluated_at": None,
                "test_size": 0,
                "dataset_source": None,
            }
        return {"empty": False, **latest}

    async def get_leaderboard(self, limit: int = 20) -> list[dict]:
        rows = await self.metric_repo.list_leaderboard(limit=limit)
        return [
            {
                "model_version": r["model_version"],
                "accuracy": r["accuracy"],
                "precision": r["precision"],
                "recall": r["recall"],
                "f1": r["f1"],
                "test_size": r["test_size"],
                "evaluated_at": r["evaluated_at"],
            }
            for r in rows
        ]
