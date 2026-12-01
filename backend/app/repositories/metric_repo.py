"""Repository for MongoDB `metrics` collection."""

from datetime import datetime, timezone
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.metric import MetricModel


class MetricRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["metrics"]

    async def get_latest(self) -> Optional[dict]:
        doc = await self.collection.find_one({}, sort=[("evaluated_at", -1)])
        return MetricModel.from_mongo(doc) if doc else None

    async def list_leaderboard(self, limit: int = 20) -> list[dict]:
        cursor = (
            self.collection.find({})
            .sort([("f1", -1), ("evaluated_at", -1)])
            .limit(limit)
        )
        return [MetricModel.from_mongo(doc) async for doc in cursor]

    async def insert_metric(self, data: dict) -> dict:
        doc = {
            **data,
            "evaluated_at": data.get("evaluated_at") or datetime.now(timezone.utc),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return MetricModel.from_mongo(doc)
