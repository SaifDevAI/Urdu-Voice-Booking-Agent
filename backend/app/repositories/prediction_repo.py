"""Repository for MongoDB `prediction_logs` collection."""

from datetime import datetime, timezone
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.prediction import PredictionLogModel


class PredictionRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["prediction_logs"]

    async def create(self, data: dict) -> dict:
        doc = {
            **data,
            "created_at": datetime.now(timezone.utc),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return PredictionLogModel.from_mongo(doc)

    async def list_logs(
        self, user_id: Optional[str] = None, limit: int = 50, skip: int = 0
    ) -> tuple[list[dict], int]:
        query: dict = {}
        if user_id:
            query["user_id"] = user_id
        total = await self.collection.count_documents(query)
        cursor = self.collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
        items = [PredictionLogModel.from_mongo(doc) async for doc in cursor]
        return items, total
