"""Async MongoDB helpers using motor."""
from motor.motor_asyncio import AsyncIOMotorClient
from .config import MONGO_URI, MONGO_DB, EMPLOYEES_COLLECTION, ATTENDANCE_COLLECTION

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
