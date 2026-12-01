"""Booking CRUD request/response schemas."""

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

ServiceLiteral = Literal[
    "cleaning", "haircut", "facial", "dental_checkup", "consultation"
]
StatusLiteral = Literal["confirmed", "rescheduled", "cancelled", "completed"]


class BookingCreate(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=80)
    phone: str = Field(..., min_length=7, max_length=20)
    service: ServiceLiteral
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: str = Field(..., pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    notes: str = Field(default="", max_length=300)

    @field_validator("customer_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return v.strip()

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, v: str) -> str:
        cleaned = v.strip()
        if not re.fullmatch(r"[+\d\s\-()]{7,20}", cleaned):
            raise ValueError("Phone number format is invalid")
        return cleaned


class BookingUpdate(BaseModel):
    customer_name: Optional[str] = Field(default=None, min_length=2, max_length=80)
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    service: Optional[ServiceLiteral] = None
    date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    time: Optional[str] = Field(default=None, pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    status: Optional[StatusLiteral] = None
    notes: Optional[str] = Field(default=None, max_length=300)


class BookingResponse(BaseModel):
    id: str
    user_id: str
    customer_name: str
    phone: str
    service: ServiceLiteral
    date: str
    time: str
    status: StatusLiteral
    notes: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class PaginatedBookings(BaseModel):
    items: list[BookingResponse]
    total: int
    limit: int
    skip: int
