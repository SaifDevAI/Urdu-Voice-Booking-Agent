"""User MongoDB document model."""

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class UserModel(BaseModel):
    """Represents a user record stored in MongoDB `users` collection."""

    id: Optional[str] = None
    name: str
    email: EmailStr
    hashed_password: str
    role: Literal["user", "admin"] = "user"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_mongo(cls, doc: dict) -> dict:
        return {
            "id": str(doc["_id"]),
            "name": doc["name"],
            "email": doc["email"],
            "role": doc.get("role", "user"),
            "created_at": doc.get("created_at"),
        }
