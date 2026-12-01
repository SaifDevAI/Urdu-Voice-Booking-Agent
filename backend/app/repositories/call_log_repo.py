"""Repository for MongoDB `call_logs` collection."""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.call_log import CallLogModel


class CallLogRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["call_logs"]

    async def create(self, data: dict) -> dict:
        doc = {
            **data,
            "created_at": datetime.now(timezone.utc),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return CallLogModel.from_mongo(doc)

    async def update_summary(self, call_id: str, summary: str) -> None:
        if not ObjectId.is_valid(call_id):
            return
        await self.collection.update_one(
            {"_id": ObjectId(call_id)},
            {"$set": {"summary": summary}},
        )

    async def list_calls(
        self, user_id: Optional[str] = None, limit: int = 20, skip: int = 0
    ) -> tuple[list[dict], int]:
        query: dict = {}
        if user_id:
            query["user_id"] = user_id
        total = await self.collection.count_documents(query)
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = [CallLogModel.from_mongo(doc) async for doc in cursor]
        return items, total
