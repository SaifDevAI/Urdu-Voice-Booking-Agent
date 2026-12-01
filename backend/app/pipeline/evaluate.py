"""Stage 5 — Evaluate: evaluates predict_intent on stratified 20% test split, computes Accuracy, Precision, Recall, F1, Confusion Matrix, and ROC data, and stores results in MongoDB."""

import asyncio
from datetime import datetime, timezone
from typing import Optional

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    auc,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_curve,
)
from sklearn.model_selection import train_test_split

from app.config import get_settings
from app.database import close_mongo, connect_to_mongo, get_database
from app.pipeline.clean import clean_dataset
from app.pipeline.features import fit_and_save_features
from app.pipeline.gather import DATASET_SOURCE, gather_dataset
from app.pipeline.model import VALID_INTENTS, model_registry
from app.repositories.metric_repo import MetricRepository
from app.utils.logger import get_logger

logger = get_logger("pipeline.evaluate")


def compute_metrics_report(
    y_true: list[str],
    y_pred: list[str],
    confidences: list[float],
    labels: list[str],
) -> dict:
    """Compute Accuracy, Precision, Recall, F1, Confusion Matrix, and OvR ROC data."""
    acc = float(accuracy_score(y_true, y_pred))
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, average="weighted", zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()

    # One-vs-Rest ROC curve points using predicted confidence when class matches prediction
    roc_data: list[dict] = []
    y_true_arr = np.array(y_true)
    y_pred_arr = np.array(y_pred)
    conf_arr = np.array(confidences, dtype=float)

    for label in labels:
        binary_true = (y_true_arr == label).astype(int)
        if binary_true.sum() == 0 or binary_true.sum() == len(binary_true):
            continue
        # Score for this class: confidence if predicted as label, else (1 - confidence) / (K - 1)
        scores = np.where(
            y_pred_arr == label,
            conf_arr,
            np.clip((1.0 - conf_arr) / max(1, len(labels) - 1), 0.0, 1.0),
        )
        fpr, tpr, _ = roc_curve(binary_true, scores)
        roc_auc = float(auc(fpr, tpr))
        roc_data.append(
            {
                "label": label,
                "auc": round(roc_auc, 4),
                "points": [
                    {"fpr": round(float(x), 4), "tpr": round(float(y), 4)}
                    for x, y in zip(fpr, tpr)
                ],
            }
        )

    return {
        "accuracy": round(acc, 4),
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "confusion_matrix": {"labels": labels, "matrix": cm},
        "roc_data": roc_data or None,
    }


async def run_evaluation(max_samples: Optional[int] = None) -> dict:
    """Execute gather -> clean -> train/test split -> features -> Gemini evaluation -> MongoDB."""
    settings = get_settings()
    if not settings.has_gemini:
        raise RuntimeError(
            "GEMINI_API_KEY is required to run real model evaluation. "
            "Set GEMINI_API_KEY in .env and re-run."
        )

    raw_df, _ = gather_dataset()
    clean_df, _ = clean_dataset(raw_df)

    train_df, test_df = train_test_split(
        clean_df,
        test_size=0.2,
        stratify=clean_df["intent"],
        random_state=42,
    )

    # Fit feature transformations strictly on TRAIN split
    fit_and_save_features(train_df)

    if max_samples is not None and max_samples < len(test_df):
        test_df = test_df.sample(n=max_samples, random_state=42)

    model_registry.load()

    y_true: list[str] = []
    y_pred: list[str] = []
    confidences: list[float] = []

    for row in test_df.to_dict(orient="records"):
        result = await model_registry.predict_intent(row["utterance"], row.get("language"))
        y_true.append(row["intent"])
        y_pred.append(result["intent"])
        confidences.append(float(result["confidence"]))

    labels = list(VALID_INTENTS)
    computed = compute_metrics_report(y_true, y_pred, confidences, labels)

    payload = {
        **computed,
        "model_version": settings.gemini_model,
        "evaluated_at": datetime.now(timezone.utc),
        "test_size": int(len(test_df)),
        "dataset_source": DATASET_SOURCE,
    }

    await connect_to_mongo()
    try:
        db = get_database()
        repo = MetricRepository(db)
        stored = await repo.insert_metric(payload)
        logger.info("Stored evaluation metrics in MongoDB: %s", stored.get("id"))
    finally:
        await model_registry.close()
        await close_mongo()

    return payload


if __name__ == "__main__":
    summary = asyncio.run(run_evaluation())
    print(summary)
