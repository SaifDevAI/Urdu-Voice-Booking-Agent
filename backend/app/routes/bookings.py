"""Bookings CRUD routes: GET/POST /bookings and GET/PUT/DELETE /bookings/{id}."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status

from app.auth import get_current_user
from app.deps import get_booking_service
from app.schemas.booking import (
    BookingCreate,
    BookingResponse,
    BookingUpdate,
    PaginatedBookings,
)
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.get("", response_model=PaginatedBookings)
async def list_bookings(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    skip: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> dict:
    return await booking_service.list_bookings(
        current_user=current_user,
        status=status_filter,
        date=date,
        limit=limit,
        skip=skip,
    )


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    payload: BookingCreate,
    current_user: dict = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> dict:
    return await booking_service.create_booking(current_user=current_user, payload=payload)


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: str,
    current_user: dict = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> dict:
    return await booking_service.get_booking(current_user=current_user, booking_id=booking_id)


@router.put("/{booking_id}", response_model=BookingResponse)
async def update_booking(
    booking_id: str,
    payload: BookingUpdate,
    current_user: dict = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> dict:
    return await booking_service.update_booking(
        current_user=current_user, booking_id=booking_id, payload=payload
    )


@router.delete("/{booking_id}")
async def delete_booking(
    booking_id: str,
    current_user: dict = Depends(get_current_user),
    booking_service: BookingService = Depends(get_booking_service),
) -> dict:
    return await booking_service.delete_booking(current_user=current_user, booking_id=booking_id)
