"""Async MongoDB helpers using motor."""
from motor.motor_asyncio import AsyncIOMotorClient
from .config import (
    MONGO_URI, MONGO_DB, EMPLOYEES_COLLECTION, ATTENDANCE_COLLECTION,
    FACE_REJECTIONS_COLLECTION, EMBEDDINGS_METADATA_COLLECTION,
    SYSTEM_SETTINGS_COLLECTION, AUDIT_LOGS_COLLECTION
)

_client: AsyncIOMotorClient = None
_db = None


def get_client():
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URI)
    return _client


def get_db():
    global _db
    if _db is None:
        _db = get_client()[MONGO_DB]
    return _db


def employees_collection():
    return get_db()[EMPLOYEES_COLLECTION]


def attendance_collection():
    return get_db()[ATTENDANCE_COLLECTION]


def face_rejections_collection():
    return get_db()[FACE_REJECTIONS_COLLECTION]


def embeddings_metadata_collection():
    return get_db()[EMBEDDINGS_METADATA_COLLECTION]


def system_settings_collection():
    return get_db()[SYSTEM_SETTINGS_COLLECTION]


def audit_logs_collection():
    return get_db()[AUDIT_LOGS_COLLECTION]

