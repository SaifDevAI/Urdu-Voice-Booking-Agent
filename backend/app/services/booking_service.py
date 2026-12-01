"""Booking service handling availability checks, CRUD, and agent booking actions."""

from typing import Optional

from app.repositories.booking_repo import BookingRepository
from app.schemas.booking import BookingCreate, BookingUpdate
from app.utils.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError

SERVICE_CATALOG = {
    "cleaning": {"label": "Teeth / Skin Cleaning", "price_pkr": 2500},
    "haircut": {"label": "Haircut & Styling", "price_pkr": 1500},
    "facial": {"label": "Hydra Facial", "price_pkr": 4000},
    "dental_checkup": {"label": "Dental Checkup", "price_pkr": 2000},
    "consultation": {"label": "Doctor / Specialist Consultation", "price_pkr": 1800},
}


class BookingService:
    def __init__(self, booking_repo: BookingRepository):
        self.booking_repo = booking_repo

    @staticmethod
    def _validate_business_hours(time_str: str) -> None:
        hour = int(time_str.split(":")[0])
        if hour < 9 or hour >= 21:
            raise BadRequestError("Clinic/salon hours are 09:00 to 21:00.")

    @staticmethod
    def _ensure_access(current_user: dict, booking: dict) -> None:
        is_privileged = current_user.get("role") in ("admin", "service")
        if not is_privileged and booking.get("user_id") != current_user.get("id"):
            raise ForbiddenError("You do not have access to this booking.")

    async def list_bookings(
        self,
        current_user: dict,
        status: Optional[str] = None,
        date: Optional[str] = None,
        limit: int = 20,
        skip: int = 0,
    ) -> dict:
        user_filter = (
            None if current_user.get("role") in ("admin", "service") else current_user["id"]
        )
        items, total = await self.booking_repo.list_bookings(
            user_id=user_filter, status=status, date=date, limit=limit, skip=skip
        )
        return {"items": items, "total": total, "limit": limit, "skip": skip}

    async def create_booking(self, current_user: dict, payload: BookingCreate) -> dict:
        self._validate_business_hours(payload.time)
        conflict = await self.booking_repo.find_conflict(
            payload.date, payload.time, payload.service
        )
        if conflict:
            raise ConflictError(
                f"Slot {payload.date} at {payload.time} for {payload.service} is already booked."
            )
        doc = {
            **payload.model_dump(),
            "user_id": current_user["id"],
            "status": "confirmed",
        }
        return await self.booking_repo.create(doc)

    async def get_booking(self, current_user: dict, booking_id: str) -> dict:
        booking = await self.booking_repo.find_by_id(booking_id)
        if not booking:
            raise NotFoundError("Booking not found")
        self._ensure_access(current_user, booking)
        return booking

    async def update_booking(
        self, current_user: dict, booking_id: str, payload: BookingUpdate
    ) -> dict:
        existing = await self.get_booking(current_user, booking_id)
        updates = payload.model_dump(exclude_none=True)
        if not updates:
            return existing

        new_date = updates.get("date", existing["date"])
        new_time = updates.get("time", existing["time"])
        new_service = updates.get("service", existing["service"])
        self._validate_business_hours(new_time)

        if any(k in updates for k in ("date", "time", "service")):
            conflict = await self.booking_repo.find_conflict(
                new_date, new_time, new_service, exclude_id=booking_id
            )
            if conflict:
                raise ConflictError("Requested reschedule slot is already taken.")
            if "status" not in updates:
                updates["status"] = "rescheduled"

        updated = await self.booking_repo.update(booking_id, updates)
        if not updated:
            raise NotFoundError("Booking not found")
        return updated

    async def delete_booking(self, current_user: dict, booking_id: str) -> dict:
        await self.get_booking(current_user, booking_id)
        deleted = await self.booking_repo.delete(booking_id)
        if not deleted:
            raise NotFoundError("Booking not found")
        return {"deleted": True, "id": booking_id}

    async def apply_agent_action(
        self, current_user: dict, intent: str, slots: dict
    ) -> tuple[Optional[dict], Optional[str]]:
        """Execute booking tool action when detected intent has sufficient slots."""
        service = slots.get("service")
        date = slots.get("date")
        time = slots.get("time")
        phone = slots.get("phone")
        name = slots.get("customer_name") or current_user.get("name") or "Guest Caller"

        if intent == "book" and service and date and time:
            # Accept only YYYY-MM-DD and HH:MM if Gemini extracted exact formats
            if len(str(date)) == 10 and len(str(time)) == 5:
                try:
                    booking = await self.create_booking(
                        current_user,
                        BookingCreate(
                            customer_name=str(name),
                            phone=str(phone or "0300-0000000"),
                            service=service,
                            date=str(date),
                            time=str(time),
                            notes="Booked via Urdu AI agent",
                        ),
                    )
                    return booking, None
                except (ConflictError, BadRequestError) as exc:
                    return None, f"معذرت، یہ وقت دستیاب نہیں ہے ({exc.detail})۔ براہ کرم کوئی اور وقت بتائیں۔"

        if intent == "cancel" and phone:
            active = await self.booking_repo.find_latest_active_by_phone(str(phone))
            if active:
                cancelled = await self.booking_repo.update(
                    active["id"], {"status": "cancelled"}
                )
                return cancelled, None

        if intent == "reschedule" and phone and (date or time):
            active = await self.booking_repo.find_latest_active_by_phone(str(phone))
            if active:
                new_date = str(date) if date and len(str(date)) == 10 else active["date"]
                new_time = str(time) if time and len(str(time)) == 5 else active["time"]
                try:
                    updated = await self.update_booking(
                        current_user,
                        active["id"],
                        BookingUpdate(date=new_date, time=new_time),
                    )
                    return updated, None
                except (ConflictError, BadRequestError):
                    return None, "معذرت، نیا وقت دستیاب نہیں ہے۔ براہ کرم دوسرا وقت بتائیں۔"

        return None, None
