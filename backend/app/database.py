"""Async MongoDB connection (Motor) and collection index management."""

from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.config import get_settings
from app.utils.errors import DatabaseUnavailableError
from app.utils.logger import get_logger

logger = get_logger("app.database")


class MongoManager:
    """Holds the Motor client and database handle for the application lifecycle."""

    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


mongo = MongoManager()


async def connect_to_mongo() -> None:
    """Connect to MongoDB and ensure required indexes exist."""
    settings = get_settings()
    mongo.client = AsyncIOMotorClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=3000,
        connectTimeoutMS=3000,
    )
    mongo.db = mongo.client[settings.mongodb_db_name]
    try:
        await mongo.client.admin.command("ping")
        await ensure_indexes(mongo.db)
        logger.info("Connected to MongoDB database '%s'", settings.mongodb_db_name)
    except PyMongoError as exc:
        logger.warning(
            "MongoDB is currently unreachable at %s (%s). "
            "Start MongoDB or run docker-compose up -d before calling DB endpoints.",
            settings.mongodb_uri,
            exc,
        )


async def close_mongo() -> None:
    """Close the Motor client cleanly on shutdown."""
    if mongo.client is not None:
        mongo.client.close()
        mongo.client = None
        mongo.db = None
        logger.info("Closed MongoDB connection")


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    """Create required MongoDB indexes across core collections."""
    await db["users"].create_index([("email", ASCENDING)], unique=True, name="idx_users_email")
    await db["bookings"].create_index([("phone", ASCENDING)], name="idx_bookings_phone")
    await db["bookings"].create_index([("date", ASCENDING)], name="idx_bookings_date")
    await db["bookings"].create_index([("user_id", ASCENDING)], name="idx_bookings_user_id")
    await db["prediction_logs"].create_index(
        [("created_at", DESCENDING)], name="idx_prediction_logs_created_at"
    )
    await db["call_logs"].create_index(
        [("created_at", DESCENDING)], name="idx_call_logs_created_at"
    )
    await db["metrics"].create_index(
        [("evaluated_at", DESCENDING)], name="idx_metrics_evaluated_at"
    )


def get_database() -> AsyncIOMotorDatabase:
    """Return active database handle or raise 503 if not initialized."""
    if mongo.db is None:
        raise DatabaseUnavailableError("Database connection is not initialized")
    return mongo.db
