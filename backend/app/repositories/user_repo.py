"""Repository for MongoDB `users` collection."""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.user import UserModel


class UserRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db["users"]

    async def find_by_email(self, email: str) -> Optional[dict]:
        return await self.collection.find_one({"email": email.lower().strip()})

    async def find_by_id(self, user_id: str) -> Optional[dict]:
        if not ObjectId.is_valid(user_id):
            return None
        doc = await self.collection.find_one({"_id": ObjectId(user_id)})
        return UserModel.from_mongo(doc) if doc else None

    async def create(self, name: str, email: str, hashed_password: str, role: str = "user") -> dict:
        doc = {
            "name": name.strip(),
            "email": email.lower().strip(),
            "hashed_password": hashed_password,
            "role": role,
            "created_at": datetime.now(timezone.utc),
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return UserModel.from_mongo(doc)

    async def list_users(self, limit: int = 20, skip: int = 0) -> tuple[list[dict], int]:
        total = await self.collection.count_documents({})
        cursor = self.collection.find({}).sort("created_at", -1).skip(skip).limit(limit)
        items = [UserModel.from_mongo(doc) async for doc in cursor]
        return items, total

    async def update_role(self, user_id: str, role: str) -> Optional[dict]:
        if not ObjectId.is_valid(user_id):
            return None
        await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": {"role": role}},
        )
        return await self.find_by_id(user_id)
