"""MongoDB Atlas connection (synchronous PyMongo)."""

import logging

import certifi
from pymongo import ASCENDING, GEOSPHERE, MongoClient
from pymongo.database import Database

from app.core.config import get_settings

logger = logging.getLogger("vetsight.db")

_client: MongoClient | None = None
_database: Database | None = None


def connect_to_mongodb() -> None:
    """Open the connection, check it works, and make sure the indexes exist."""
    global _client, _database
    settings = get_settings()

    _client = MongoClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=8000,
        tz_aware=True,  # datetimes read from MongoDB are timezone-aware (UTC)
        tlsCAFile=certifi.where(),  # avoids SSL certificate problems on Windows
    )
    _client.admin.command("ping")  # fails fast if the URI, password or IP access list is wrong
    _database = _client[settings.database_name]
    create_indexes(_database)
    logger.info("MongoDB connected successfully (database: %s)", settings.database_name)


def close_mongodb_connection() -> None:
    global _client, _database
    if _client is not None:
        _client.close()
    _client = None
    _database = None


def get_database() -> Database:
    if _database is None:
        raise RuntimeError("MongoDB is not connected yet.")
    return _database


def create_indexes(db: Database) -> None:
    """Indexes are created only if they do not exist yet, so this is safe to run on every start."""
    # users: one account per email, GeoJSON index for "nearest vet" searches later
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.users.create_index([("location", GEOSPHERE)])
    db.users.create_index([("role", ASCENDING), ("status", ASCENDING)])

    # pending signups waiting for OTP. Documents are removed 1 hour after the OTP expires.
    db.pendingRegistrations.create_index([("email", ASCENDING)], unique=True)
    db.pendingRegistrations.create_index([("otpExpiresAt", ASCENDING)], expireAfterSeconds=3600)

    # tokens revoked by logout. Documents are removed automatically when the token would expire anyway.
    db.revokedTokens.create_index([("jti", ASCENDING)], unique=True)
    db.revokedTokens.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0)

    # notifications of one user, newest first
    db.notifications.create_index([("userId", ASCENDING), ("createdAt", -1)])
