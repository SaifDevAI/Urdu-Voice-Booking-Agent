"""Stage 2 — Clean: handles missing values, deduplication, outlier removal, and Urdu/Roman-Urdu text normalization."""

import re
import unicodedata
from pathlib import Path
from typing import Optional

import pandas as pd

from app.utils.logger import get_logger

logger = get_logger("pipeline.clean")

PROCESSED_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"
DEFAULT_CLEAN_CSV = PROCESSED_DIR / "urdu_booking_intents_clean.csv"

_WHITESPACE_RE = re.compile(r"\s+")
_LATIN_RE = re.compile(r"[A-Za-z]+")


def normalize_urdu_text(text: str) -> str:
    """Normalize Unicode forms, Arabic/Urdu letter variants, whitespace, and Latin casing."""
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKC", text)
    # Unify Arabic yeh/kaf codepoints to standard Urdu forms
    text = text.replace("\u064a", "\u06cc").replace("\u0649", "\u06cc").replace("\u0643", "\u06a9")
    text = _LATIN_RE.sub(lambda m: m.group(0).lower(), text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def clean_dataset(df: pd.DataFrame, output_path: Optional[Path] = None) -> tuple[pd.DataFrame, dict]:
    """Run cleaning steps and write processed CSV. Returns cleaned DataFrame and summary."""
    rows_before = int(len(df))
    working = df.copy()

    # 1. Missing values
    nulls_before = int(working.isna().sum().sum())
    working["utterance"] = working["utterance"].astype(str).map(normalize_urdu_text)
    working = working.replace({"utterance": {"": None}})
    working = working.dropna(subset=["utterance", "intent", "service", "language"]).copy()
    nulls_removed = rows_before - int(len(working))

    # 2. Enforced types and recomputed length
    working["hour_of_day"] = pd.to_numeric(working["hour_of_day"], errors="coerce")
    working = working.dropna(subset=["hour_of_day"]).copy()
    working["hour_of_day"] = working["hour_of_day"].astype(int)
    working["utterance_length_chars"] = working["utterance"].str.len().astype(int)

    # 3. Outlier check (valid hour 0..23 and reasonable utterance length 3..500)
    pre_outlier = int(len(working))
    working = working[
        (working["hour_of_day"].between(0, 23))
        & (working["utterance_length_chars"].between(3, 500))
    ].copy()
    outliers_removed = pre_outlier - int(len(working))

    # 4. Duplicate removal
    pre_dedup = int(len(working))
    working = working.drop_duplicates(subset=["utterance", "intent"]).reset_index(drop=True)
    duplicates_removed = pre_dedup - int(len(working))

    target = output_path or DEFAULT_CLEAN_CSV
    target.parent.mkdir(parents=True, exist_ok=True)
    working.to_csv(target, index=False, encoding="utf-8")

    summary = {
        "rows_before": rows_before,
        "rows_after": int(len(working)),
        "nulls_in_raw": nulls_before,
        "nulls_removed": nulls_removed,
        "outliers_removed": outliers_removed,
        "duplicates_removed": duplicates_removed,
        "output_path": str(target),
    }
    logger.info("Clean stage before/after summary: %s", summary)
    return working, summary
