from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.models.enums import CalendarQueueOperation, CalendarSyncStatus, EventLifecycleStatus


class CalendarProviderError(RuntimeError):
    def __init__(self, code: str, message: str, retryable: bool = True) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class CalendarProvider(Protocol):
    def create(self, event: "CalendarEvent") -> str: ...
    def update(self, calendar_event_id: str, event: "CalendarEvent") -> None: ...
    def delete(self, calendar_event_id: str) -> None: ...


class CalendarEvent(BaseModel):
    event_id: UUID
    title: str
    start_datetime_utc: datetime
    end_datetime_utc: datetime | None = None
    timezone: str
    location: str | None = None
    deleted: bool = False
    lifecycle_status: EventLifecycleStatus
    calendar_projection_required: bool
    calendar_event_id: str | None = None
    calendar_sync_status: CalendarSyncStatus = CalendarSyncStatus.NOT_REQUIRED


class CalendarQueueRecord(BaseModel):
    queue_id: UUID = Field(default_factory=uuid4)
    event_id: UUID
    operation: CalendarQueueOperation
    status: CalendarSyncStatus = CalendarSyncStatus.PENDING
    attempt_count: int = 0
    next_attempt_at: datetime | None = None
    last_attempt_at: datetime | None = None
    last_error_code: str | None = None
    last_error_message: str | None = None
    version: int = 1


class CalendarProjectionService:
    """Queues projection work without making Calendar authoritative."""

    def __init__(self, provider: CalendarProvider, max_attempts: int = 5) -> None:
        self.provider = provider
        self.max_attempts = max_attempts
        self.events: dict[UUID, CalendarEvent] = {}
        self.queue: dict[UUID, CalendarQueueRecord] = {}

    def record_event(self, event: CalendarEvent) -> CalendarEvent:
        self.events[event.event_id] = event
        return event

    def enqueue_for_event(self, event_id: UUID, now: datetime | None = None) -> CalendarQueueRecord | None:
        event = self._event(event_id)
        now = now or datetime.now(UTC)
        if event.lifecycle_status is EventLifecycleStatus.CONFIRMED and event.calendar_projection_required and not event.deleted:
            operation = CalendarQueueOperation.UPDATE if event.calendar_event_id else CalendarQueueOperation.CREATE
            event.calendar_sync_status = CalendarSyncStatus.PENDING
        elif event.calendar_event_id:
            operation = CalendarQueueOperation.DELETE
            event.calendar_sync_status = CalendarSyncStatus.PENDING
        else:
            event.calendar_sync_status = CalendarSyncStatus.NOT_REQUIRED
            self.queue.pop(event_id, None)
            return None

        current = self.queue.get(event_id)
        if current and current.status in {CalendarSyncStatus.PENDING, CalendarSyncStatus.RETRY}:
            current.operation = operation
            current.next_attempt_at = now
            current.last_error_code = None
            current.last_error_message = None
            return current
        record = CalendarQueueRecord(event_id=event_id, operation=operation, next_attempt_at=now)
        self.queue[event_id] = record
        return record

    def retry_now(self, event_id: UUID, now: datetime | None = None) -> CalendarQueueRecord:
        record = self.queue.get(event_id)
        if record is None:
            raise ValueError("calendar queue item does not exist")
        record.status = CalendarSyncStatus.RETRY
        record.next_attempt_at = now or datetime.now(UTC)
        return record

    def process_due(self, now: datetime | None = None) -> dict[str, int]:
        now = now or datetime.now(UTC)
        summary = {"succeeded": 0, "retried": 0, "failed": 0, "skipped": 0}
        for record in sorted(self.queue.values(), key=lambda item: item.queue_id.hex):
            if record.status not in {CalendarSyncStatus.PENDING, CalendarSyncStatus.RETRY} or (record.next_attempt_at and record.next_attempt_at > now):
                summary["skipped"] += 1
                continue
            event = self._event(record.event_id)
            record.last_attempt_at = now
            record.attempt_count += 1
            try:
                if record.operation is CalendarQueueOperation.CREATE:
                    event.calendar_event_id = self.provider.create(event)
                elif record.operation is CalendarQueueOperation.UPDATE:
                    if not event.calendar_event_id: raise CalendarProviderError("MISSING_CALENDAR_ID", "Cannot update without a Calendar event ID", retryable=False)
                    self.provider.update(event.calendar_event_id, event)
                elif record.operation is CalendarQueueOperation.DELETE:
                    if event.calendar_event_id: self.provider.delete(event.calendar_event_id)
                    event.calendar_event_id = None
                record.status = CalendarSyncStatus.SYNCED
                record.next_attempt_at = None
                event.calendar_sync_status = CalendarSyncStatus.SYNCED if not record.operation is CalendarQueueOperation.DELETE else CalendarSyncStatus.NOT_REQUIRED
                summary["succeeded"] += 1
            except CalendarProviderError as error:
                record.last_error_code = error.code
                record.last_error_message = str(error)
                if error.retryable and record.attempt_count < self.max_attempts:
                    record.status = CalendarSyncStatus.RETRY
                    record.next_attempt_at = now + timedelta(minutes=2 ** (record.attempt_count - 1))
                    event.calendar_sync_status = CalendarSyncStatus.RETRY
                    summary["retried"] += 1
                else:
                    record.status = CalendarSyncStatus.FAILED
                    record.next_attempt_at = None
                    event.calendar_sync_status = CalendarSyncStatus.FAILED
                    summary["failed"] += 1
        return summary

    def _event(self, event_id: UUID) -> CalendarEvent:
        try: return self.events[event_id]
        except KeyError as error: raise ValueError("event does not exist") from error
