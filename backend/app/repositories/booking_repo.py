"""Repository for MongoDB `bookings` collection."""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.booking import BookingModel


class BookingRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["bookings"]

    async def list_bookings(
        self,
        user_id: Optional[str] = None,
        status: Optional[str] = None,
        date: Optional[str] = None,
        limit: int = 20,
        skip: int = 0,
    ) -> tuple[list[dict], int]:
        query: dict = {}
        if user_id:
            query["user_id"] = user_id
        if status:
            query["status"] = status
        if date:
            query["date"] = date

        total = await self.collection.count_documents(query)
        cursor = (
            self.collection.find(query)
            .sort([("date", 1), ("time", 1), ("created_at", -1)])
            .skip(skip)
            .limit(limit)
        )
        items = [BookingModel.from_mongo(doc) async for doc in cursor]
        return items, total

    async def find_by_id(self, booking_id: str) -> Optional[dict]:
        if not ObjectId.is_valid(booking_id):
            return None
        doc = await self.collection.find_one({"_id": ObjectId(booking_id)})
        return BookingModel.from_mongo(doc) if doc else None

    async def find_conflict(
        self,
        date: str,
        time: str,
        service: str,
        exclude_id: Optional[str] = None,
    ) -> Optional[dict]:
        query: dict = {
            "date": date,
            "time": time,
            "service": service,
            "status": {"$in": ["confirmed", "rescheduled"]},
        }
        if exclude_id and ObjectId.is_valid(exclude_id):
            query["_id"] = {"$ne": ObjectId(exclude_id)}
        doc = await self.collection.find_one(query)
        return BookingModel.from_mongo(doc) if doc else None

    async def find_latest_active_by_phone(self, phone: str) -> Optional[dict]:
        doc = await self.collection.find_one(
            {"phone": phone, "status": {"$in": ["confirmed", "rescheduled"]}},
            sort=[("created_at", -1)],
        )
        return BookingModel.from_mongo(doc) if doc else None

    async def create(self, data: dict) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            **data,
            "created_at": now,
            "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return BookingModel.from_mongo(doc)

    async def update(self, booking_id: str, updates: dict) -> Optional[dict]:
        if not ObjectId.is_valid(booking_id):
            return None
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.collection.update_one(
            {"_id": ObjectId(booking_id)},
            {"$set": updates},
        )
        return await self.find_by_id(booking_id)

    async def delete(self, booking_id: str) -> bool:
        if not ObjectId.is_valid(booking_id):
            return False
        result = await self.collection.delete_one({"_id": ObjectId(booking_id)})
        return result.deleted_count > 0
