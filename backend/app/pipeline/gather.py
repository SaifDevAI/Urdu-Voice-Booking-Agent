"""Stage 1 — Gather: loads raw Urdu booking CSV, validates each row with Pydantic, rejects invalid rows, and optionally stores raw records in MongoDB."""

from pathlib import Path
from typing import Literal, Optional

import pandas as pd
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field, ValidationError

from app.utils.logger import get_logger

logger = get_logger("pipeline.gather")

DATASET_SOURCE = (
    "synthetically generated Urdu booking utterances for the course project, "
    "labelled by intent — to be replaced / extended with real collected utterances "
    "with instructor approval"
)

DEFAULT_RAW_CSV = Path(__file__).resolve().parents[2] / "data" / "raw" / "urdu_booking_intents.csv"


class RawUtteranceRow(BaseModel):
    """Schema validating each row of the raw dataset."""

    utterance: str = Field(..., min_length=1)
    intent: Literal["book", "cancel", "reschedule", "faq", "price", "hours"]
    service: Literal["cleaning", "haircut", "facial", "dental_checkup", "consultation"]
    language: Literal["ur", "roman_ur", "mixed_ur_en"]
    hour_of_day: int = Field(..., ge=0, le=23)
    utterance_length_chars: int = Field(..., ge=1)


def gather_dataset(csv_path: Optional[Path] = None) -> tuple[pd.DataFrame, dict]:
    """Load raw CSV, validate every row via Pydantic, log and drop invalid rows."""
    path = csv_path or DEFAULT_RAW_CSV
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {path}")

    raw_df = pd.read_csv(path, keep_default_na=False)
    valid_rows: list[dict] = []
    rejected = 0

    for idx, row in raw_df.iterrows():
        try:
            validated = RawUtteranceRow(**row.to_dict())
            valid_rows.append(validated.model_dump())
        except (ValidationError, TypeError, ValueError) as exc:
            rejected += 1
            logger.warning("Rejected invalid row %s: %s", idx, exc)

    df = pd.DataFrame(valid_rows)
    summary = {
        "source": DATASET_SOURCE,
        "path": str(path),
        "total_read": int(len(raw_df)),
        "valid_rows": int(len(df)),
        "rejected_rows": rejected,
    }
    logger.info("Gather stage complete: %s", summary)
    return df, summary


async def store_raw_in_mongo(db: AsyncIOMotorDatabase, df: pd.DataFrame) -> int:
    """Persist validated raw dataset rows to MongoDB `raw_dataset` collection."""
    if df.empty:
        return 0
    await db["raw_dataset"].delete_many({})
    records = [{**row, "source": DATASET_SOURCE} for row in df.to_dict(orient="records")]
    await db["raw_dataset"].insert_many(records)
    return len(records)
