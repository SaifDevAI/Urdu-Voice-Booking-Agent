"""Stage 3 — Features: fits TF-IDF, One-Hot Encoding, and StandardScaler on TRAIN ONLY and saves with joblib for evaluation analysis and documented fallback confidence."""

from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.utils.logger import get_logger

logger = get_logger("pipeline.features")

DEFAULT_PIPELINE_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "processed" / "feature_pipeline.joblib"
)


def build_feature_transformer() -> ColumnTransformer:
    """Build 3-stage ColumnTransformer: TF-IDF, OneHotEncoder, StandardScaler."""
    return ColumnTransformer(
        transformers=[
            (
                "tfidf",
                TfidfVectorizer(ngram_range=(1, 2), max_features=2000),
                "utterance",
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                ["service", "language"],
            ),
            (
                "num",
                StandardScaler(),
                ["hour_of_day", "utterance_length_chars"],
            ),
        ]
    )


def fit_and_save_features(
    train_df: pd.DataFrame, output_path: Optional[Path] = None
) -> dict:
    """Fit transformations on TRAIN split ONLY, compute class TF-IDF centroids, and save."""
    transformer = build_feature_transformer()
    X_train = transformer.fit_transform(train_df)

    # Compute mean TF-IDF centroid per intent from TRAIN ONLY for documented fallback scoring.
    tfidf: TfidfVectorizer = transformer.named_transformers_["tfidf"]
    tfidf_train = tfidf.transform(train_df["utterance"])
    centroids: dict[str, np.ndarray] = {}
    for intent_label in sorted(train_df["intent"].unique()):
        mask = (train_df["intent"] == intent_label).to_numpy()
        centroids[intent_label] = np.asarray(tfidf_train[mask].mean(axis=0))

    bundle = {
        "transformer": transformer,
        "centroids": centroids,
        "feature_count": int(X_train.shape[1]),
    }

    target = output_path or DEFAULT_PIPELINE_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, target)
    logger.info("Saved train-only feature pipeline (%d features) to %s", X_train.shape[1], target)
    return bundle


def load_feature_bundle(path: Optional[Path] = None) -> Optional[dict]:
    """Load saved joblib feature bundle if present."""
    target = path or DEFAULT_PIPELINE_PATH
    if not target.exists():
        return None
    return joblib.load(target)


def compute_fallback_confidence(text: str, predicted_intent: str, bundle: Optional[dict]) -> float:
    """Compute documented TF-IDF cosine similarity score against train intent centroids."""
    if not bundle:
        return 0.0
    centroids = bundle.get("centroids", {})
    centroid = centroids.get(predicted_intent)
    if centroid is None:
        return 0.0
    tfidf = bundle["transformer"].named_transformers_["tfidf"]
    vec = tfidf.transform([text])
    score = float(cosine_similarity(vec, centroid)[0][0])
    return round(max(0.0, min(1.0, score)), 4)
