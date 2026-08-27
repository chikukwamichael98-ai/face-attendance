import asyncio

import pytest

from app.services.attendance_service import (
    AttendanceConflictError,
    AttendanceDuplicateError,
    record_attendance_event,
)
import app.services.attendance_service as attendance_service


class DuplicateKeyError(Exception):
    pass


class FakeCollection:
    def __init__(self, docs=None):
        self.docs = list(docs or [])
        self.inserted = []

    async def find_one(self, query, sort=None):
        for doc in reversed(self.docs):
            if query.get("employee_id") and doc.get("employee_id") != query["employee_id"]:
                continue
            if query.get("date") and doc.get("date") != query["date"]:
                continue
            return doc
        return None

    async def insert_one(self, doc):
        if any(
            existing.get("employee_id") == doc.get("employee_id") and existing.get("date") == doc.get("date")
            for existing in self.docs
        ):
            raise DuplicateKeyError("duplicate attendance")
        self.inserted.append(doc)
        self.docs.append({**doc, "_id": len(self.docs) + 1})
        return type("Result", (), {"inserted_id": len(self.docs)})()

    async def update_one(self, query, update):
        for doc in self.docs:
            if doc.get("_id") == query.get("_id"):
                doc.update(update.get("$set", {}))
                return type("Result", (), {"modified_count": 1})()
        return type("Result", (), {"modified_count": 0})()


class FakeEventsCollection(FakeCollection):
    pass


def test_record_attendance_event_creates_and_closes_daily_document(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)

    first = asyncio.run(record_attendance_event("E1", "Alice", timestamp=None, source="face"))
    second = asyncio.run(record_attendance_event("E1", "Alice", timestamp=None, source="face"))

    assert first["action"] == "check_in"
    assert second["action"] == "check_out"
    assert fake_collection.docs[0]["status"] == "checked_out"
    assert fake_events.inserted[0]["action"] == "check_in"


def test_record_attendance_event_handles_simultaneous_first_scans(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)
    monkeypatch.setattr(attendance_service, "DuplicateKeyError", DuplicateKeyError)

    async def run_two_scans():
        first_task = asyncio.create_task(record_attendance_event("E4", "Dora", timestamp=None, source="face"))
        second_task = asyncio.create_task(record_attendance_event("E4", "Dora", timestamp=None, source="face"))
        return await asyncio.gather(first_task, second_task, return_exceptions=True)

    results = asyncio.run(run_two_scans())
    successes = [result for result in results if not isinstance(result, Exception)]
    failures = [result for result in results if isinstance(result, Exception)]

    assert len(successes) == 1
    assert len(failures) == 1
    assert len(fake_collection.docs) == 1


def test_record_attendance_event_blocks_checkout_without_checkin(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)
    monkeypatch.setattr(attendance_service, "DuplicateKeyError", DuplicateKeyError)

    with pytest.raises(ValueError):
        asyncio.run(record_attendance_event("E5", "Evan", timestamp=None, source="logout", action="check_out"))


def test_record_attendance_event_blocks_duplicate_checkouts(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)
    monkeypatch.setattr(attendance_service, "DuplicateKeyError", DuplicateKeyError)

    asyncio.run(record_attendance_event("E2", "Bob", timestamp=None, source="face"))

    with pytest.raises(AttendanceDuplicateError):
        asyncio.run(
            record_attendance_event(
                "E2",
                "Bob",
                timestamp=None,
                source="face",
                duplicate_interval_seconds=60,
            )
        )


def test_record_attendance_event_conflicts_after_checkout(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)
    monkeypatch.setattr(attendance_service, "DuplicateKeyError", DuplicateKeyError)

    asyncio.run(record_attendance_event("E3", "Cara", timestamp=None, source="face"))
    asyncio.run(record_attendance_event("E3", "Cara", timestamp=None, source="face"))

    with pytest.raises(AttendanceConflictError):
        asyncio.run(record_attendance_event("E3", "Cara", timestamp=None, source="face"))


def test_record_attendance_event_allows_multiple_employees_same_date(monkeypatch):
    fake_collection = FakeCollection()
    fake_events = FakeEventsCollection()
    monkeypatch.setattr(attendance_service, "attendance_collection", lambda: fake_collection)
    monkeypatch.setattr(attendance_service, "attendance_events_collection", lambda: fake_events)
    monkeypatch.setattr(attendance_service, "DuplicateKeyError", DuplicateKeyError)

    first = asyncio.run(record_attendance_event("E6", "Fiona", timestamp=None, source="face"))
    second = asyncio.run(record_attendance_event("E7", "Gina", timestamp=None, source="face"))

    assert first["action"] == "check_in"
    assert second["action"] == "check_in"
    assert len(fake_collection.docs) == 2
