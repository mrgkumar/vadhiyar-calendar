from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.calendar.service import CalendarEvent, CalendarProjectionService, CalendarProviderError
from app.models.enums import CalendarSyncStatus, EventLifecycleStatus


class FakeCalendar:
    def __init__(self) -> None:
        self.created: list[str] = []
        self.updated: list[str] = []
        self.deleted: list[str] = []
        self.failure: CalendarProviderError | None = None

    def create(self, event: CalendarEvent) -> str:
        if self.failure: raise self.failure
        self.created.append(event.title)
        return "calendar-event-1"

    def update(self, calendar_event_id: str, event: CalendarEvent) -> None:
        if self.failure: raise self.failure
        self.updated.append(calendar_event_id)

    def delete(self, calendar_event_id: str) -> None:
        if self.failure: raise self.failure
        self.deleted.append(calendar_event_id)


def event(**overrides: object) -> CalendarEvent:
    values: dict[str, object] = {"event_id": uuid4(), "title": "Fictional Ceremony", "start_datetime_utc": datetime(2026, 8, 7, 10, tzinfo=UTC), "timezone": "Asia/Kolkata", "lifecycle_status": EventLifecycleStatus.CONFIRMED, "calendar_projection_required": True}
    values.update(overrides)
    return CalendarEvent(**values)


def test_confirmed_event_is_queued_even_when_readiness_is_not_ready() -> None:
    provider = FakeCalendar(); service = CalendarProjectionService(provider); record = service.record_event(event())
    queue = service.enqueue_for_event(record.event_id)
    assert queue is not None and queue.operation.value == "CREATE"
    assert service.process_due()["succeeded"] == 1
    assert record.calendar_event_id == "calendar-event-1"
    assert record.calendar_sync_status is CalendarSyncStatus.SYNCED


def test_repeated_enqueue_coalesces_and_calendar_failure_does_not_remove_event() -> None:
    provider = FakeCalendar(); service = CalendarProjectionService(provider); record = service.record_event(event()); service.enqueue_for_event(record.event_id); first = service.enqueue_for_event(record.event_id)
    assert first is not None and len(service.queue) == 1
    provider.failure = CalendarProviderError("CALENDAR_UNAVAILABLE", "temporary", retryable=True)
    summary = service.process_due()
    assert summary["retried"] == 1
    assert record.event_id in service.events
    assert record.calendar_sync_status is CalendarSyncStatus.RETRY


def test_non_retryable_failure_is_visible_without_rollback() -> None:
    provider = FakeCalendar(); service = CalendarProjectionService(provider); record = service.record_event(event()); service.enqueue_for_event(record.event_id)
    provider.failure = CalendarProviderError("PERMISSION_DENIED", "not allowed", retryable=False)
    assert service.process_due()["failed"] == 1
    assert service.queue[record.event_id].status is CalendarSyncStatus.FAILED
    assert record.calendar_sync_status is CalendarSyncStatus.FAILED
    assert record.title == "Fictional Ceremony"


def test_unconfirmed_event_is_not_projected_and_cancelled_event_is_deleted() -> None:
    provider = FakeCalendar(); service = CalendarProjectionService(provider)
    tentative = service.record_event(event(lifecycle_status=EventLifecycleStatus.TENTATIVE))
    assert service.enqueue_for_event(tentative.event_id) is None
    projected = service.record_event(event(calendar_event_id="calendar-event-2", deleted=True))
    assert service.enqueue_for_event(projected.event_id) is not None
    assert service.process_due()["succeeded"] == 1
    assert provider.deleted == ["calendar-event-2"]
