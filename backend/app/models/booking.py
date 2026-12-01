"""Booking MongoDB document model."""

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field

ALLOWED_SERVICES = (
    "cleaning",
    "haircut",
    "facial",
    "dental_checkup",
    "consultation",
)
ALLOWED_STATUSES = ("confirmed", "rescheduled", "cancelled", "completed")


class BookingModel(BaseModel):
    """Represents an appointment record stored in MongoDB `bookings` collection."""

    id: Optional[str] = None
    user_id: str
    customer_name: str
    phone: str
    service: Literal["cleaning", "haircut", "facial", "dental_checkup", "consultation"]
    date: str
    time: str
    status: Literal["confirmed", "rescheduled", "cancelled", "completed"] = "confirmed"
    notes: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_mongo(cls, doc: dict) -> dict:
        return {
            "id": str(doc["_id"]),
            "user_id": doc.get("user_id", ""),
            "customer_name": doc["customer_name"],
            "phone": doc["phone"],
            "service": doc["service"],
            "date": doc["date"],
            "time": doc["time"],
            "status": doc.get("status", "confirmed"),
            "notes": doc.get("notes", ""),
            "created_at": doc.get("created_at"),
            "updated_at": doc.get("updated_at"),
        }
