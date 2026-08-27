"""Async MongoDB helpers using motor."""
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient
from .config import (
    MONGO_URI, MONGO_DB, EMPLOYEES_COLLECTION, ATTENDANCE_COLLECTION,
    FACE_REJECTIONS_COLLECTION, EMBEDDINGS_METADATA_COLLECTION,
    SYSTEM_SETTINGS_COLLECTION, AUDIT_LOGS_COLLECTION,
    ATTENDANCE_EVENTS_COLLECTION, ATTENDANCE_ARCHIVE_COLLECTION,
)

_client: "Optional[AsyncIOMotorClient]" = None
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


def attendance_events_collection():
    return get_db()[ATTENDANCE_EVENTS_COLLECTION]


async def ensure_attendance_indexes():
    att_col = attendance_collection()
    await att_col.create_index(
        [("employee_id", 1), ("date", 1)],
        unique=True,
        name="uq_attendance_employee_date",
    )
    await att_col.create_index([("date", 1)], name="idx_attendance_date")
    await att_col.create_index([("check_in", 1)], name="idx_attendance_check_in")


async def archive_legacy_attendance_records():
    att_col = attendance_collection()
    archive_col = get_db()[ATTENDANCE_ARCHIVE_COLLECTION]

    legacy_query = {
        "$or": [
            {"date": {"$exists": False}},
            {"date": None},
            {"timestamp": {"$exists": True}, "check_in": {"$exists": False}, "check_out": {"$exists": False}},
        ]
    }

    cursor = att_col.find(legacy_query)
    archived = 0
    async for doc in cursor:
        archived_doc = dict(doc)
        archived_doc.pop("_id", None)
        await archive_col.insert_one(archived_doc)
        await att_col.delete_one({"_id": doc["_id"]})
        archived += 1

    return archived


def face_rejections_collection():
    return get_db()[FACE_REJECTIONS_COLLECTION]


def embeddings_metadata_collection():
    return get_db()[EMBEDDINGS_METADATA_COLLECTION]


def system_settings_collection():
    return get_db()[SYSTEM_SETTINGS_COLLECTION]


def audit_logs_collection():
    return get_db()[AUDIT_LOGS_COLLECTION]

