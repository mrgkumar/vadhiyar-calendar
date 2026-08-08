from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from app.auth.models import ApplicationUser
from app.calendar.service import CalendarEvent, CalendarProvider, CalendarProviderError
from app.models.enums import CalendarQueueOperation, CalendarSyncStatus, EventLifecycleStatus
from app.repositories.transactional import MutationRequest


class CalendarProcessorRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...
    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...
    def apply_batch(self, requests: list[MutationRequest], *, now: datetime | None = None): ...


class CalendarProcessingSummary:
    def __init__(self) -> None:
        self.succeeded = 0
        self.retried = 0
        self.failed = 0
        self.skipped = 0

    def as_dict(self) -> dict[str, int]:
        return {"succeeded": self.succeeded, "retried": self.retried,
                "failed": self.failed, "skipped": self.skipped}


class CalendarQueueProcessor:
    """Process durable CalendarSyncQueue rows through an injected provider.

    Google Calendar remains an outward projection. Authoritative event and
    queue state is written only after the provider call succeeds or fails with
    an explicit retryability decision.
    """

    def __init__(self, repository: CalendarProcessorRepository, provider: CalendarProvider, *, max_attempts: int = 5) -> None:
        self.repository = repository
        self.provider = provider
        self.max_attempts = max_attempts

    def process_due(self, user: ApplicationUser, *, now: datetime | None = None) -> dict[str, int]:
        current_time = (now or datetime.now(UTC)).astimezone(UTC)
        summary = CalendarProcessingSummary()
        rows = sorted(self.repository.list_rows("CalendarSyncQueue"), key=lambda row: str(row.get("QueueID", "")))
        for queue in rows:
            if queue.get("DeletedAt") or str(queue.get("Status")) not in {CalendarSyncStatus.PENDING.value, CalendarSyncStatus.RETRY.value}:
                summary.skipped += 1
                continue
            if not self._due(queue, current_time):
                summary.skipped += 1
                continue
            self._process_one(user, queue, current_time, summary)
        return summary.as_dict()

    def _process_one(self, user: ApplicationUser, queue: dict[str, Any], now: datetime,
                     summary: CalendarProcessingSummary) -> None:
        queue_id = UUID(str(queue["QueueID"]))
        event_id = UUID(str(queue["EventID"]))
        event_row = self.repository.get_row("Events", event_id)
        attempt_count = int(queue.get("AttemptCount") or 0) + 1
        try:
            if event_row is None:
                raise CalendarProviderError("EVENT_NOT_FOUND", "The authoritative event no longer exists.", retryable=False)
            event = self._event(event_row)
            operation = CalendarQueueOperation(str(queue["Operation"]))
            calendar_event_id: str | None = event.calendar_event_id
            if operation is CalendarQueueOperation.CREATE:
                calendar_event_id = self.provider.create(event)
            elif operation is CalendarQueueOperation.UPDATE:
                if not calendar_event_id:
                    raise CalendarProviderError("MISSING_CALENDAR_ID", "Cannot update without a Calendar event ID.", retryable=False)
                self.provider.update(calendar_event_id, event)
            elif operation is CalendarQueueOperation.DELETE:
                if calendar_event_id:
                    self.provider.delete(calendar_event_id)
                calendar_event_id = None
            queue_patch = {"Status": CalendarSyncStatus.SYNCED.value, "AttemptCount": attempt_count,
                           "NextAttemptAt": None, "LastAttemptAt": now.isoformat(),
                           "LastErrorCode": None, "LastErrorMessage": None}
            event_patch = {"CalendarEventID": calendar_event_id,
                           "CalendarSyncStatus": CalendarSyncStatus.NOT_REQUIRED.value if operation is CalendarQueueOperation.DELETE else CalendarSyncStatus.SYNCED.value}
            self._apply_state(user, queue, queue_patch, event_row, event_patch, now)
            summary.succeeded += 1
        except CalendarProviderError as error:
            retryable = error.retryable and attempt_count < self.max_attempts
            status = CalendarSyncStatus.RETRY if retryable else CalendarSyncStatus.FAILED
            next_attempt = now + timedelta(minutes=2 ** max(0, attempt_count - 1)) if retryable else None
            queue_patch = {"Status": status.value, "AttemptCount": attempt_count,
                           "NextAttemptAt": next_attempt.isoformat() if next_attempt else None,
                           "LastAttemptAt": now.isoformat(), "LastErrorCode": error.code,
                           "LastErrorMessage": str(error)}
            event_patch = {"CalendarSyncStatus": status.value}
            if event_row is not None:
                self._apply_state(user, queue, queue_patch, event_row, event_patch, now)
            else:
                self._apply_queue_only(user, queue, queue_patch, now)
            if retryable:
                summary.retried += 1
            else:
                summary.failed += 1

    def _apply_state(self, user: ApplicationUser, queue: dict[str, Any], queue_patch: dict[str, Any],
                     event: dict[str, Any], event_patch: dict[str, Any], now: datetime) -> None:
        queue_id = UUID(str(queue["QueueID"]))
        event_id = UUID(str(event["EventID"]))
        root = uuid5(NAMESPACE_URL, f"vadhiyar/calendar/process/{queue_id}/{queue.get('Version', 1)}")
        self.repository.apply_batch([
            MutationRequest(request_id=root, user_id=user.user_id, user_email=user.email,
                action="calendar.process.queue", entity_type="CalendarSyncQueue", entity_id=queue_id,
                operation="UPDATE", record=queue_patch, expected_version=int(queue.get("Version", 1))),
            MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{root}/event"), user_id=user.user_id, user_email=user.email,
                action="calendar.process.event", entity_type="Events", entity_id=event_id,
                operation="UPDATE", record=event_patch, expected_version=int(event.get("Version", 1))),
        ], now=now)

    def _apply_queue_only(self, user: ApplicationUser, queue: dict[str, Any], queue_patch: dict[str, Any], now: datetime) -> None:
        queue_id = UUID(str(queue["QueueID"]))
        root = uuid5(NAMESPACE_URL, f"vadhiyar/calendar/process/{queue_id}/{queue.get('Version', 1)}")
        self.repository.apply_batch([MutationRequest(request_id=root, user_id=user.user_id, user_email=user.email,
            action="calendar.process.queue", entity_type="CalendarSyncQueue", entity_id=queue_id,
            operation="UPDATE", record=queue_patch, expected_version=int(queue.get("Version", 1)))], now=now)

    @staticmethod
    def _due(queue: dict[str, Any], now: datetime) -> bool:
        value = queue.get("NextAttemptAt")
        if not value:
            return True
        try:
            return datetime.fromisoformat(str(value)).astimezone(UTC) <= now
        except ValueError:
            return True

    @staticmethod
    def _event(row: dict[str, Any]) -> CalendarEvent:
        return CalendarEvent(event_id=UUID(str(row["EventID"])), title=str(row.get("Title") or ""),
            start_datetime_utc=datetime.fromisoformat(str(row["StartDateTimeUTC"])),
            end_datetime_utc=datetime.fromisoformat(str(row["EndDateTimeUTC"])) if row.get("EndDateTimeUTC") else None,
            timezone=str(row.get("Timezone") or "UTC"), location=row.get("Location"),
            deleted=CalendarQueueProcessor._as_bool(row.get("DeletedAt")),
            lifecycle_status=EventLifecycleStatus(str(row.get("LifecycleStatus", EventLifecycleStatus.TENTATIVE.value))),
            calendar_projection_required=CalendarQueueProcessor._as_bool(row.get("CalendarProjectionRequired")),
            calendar_event_id=str(row["CalendarEventID"]) if row.get("CalendarEventID") else None,
            calendar_sync_status=CalendarSyncStatus(str(row.get("CalendarSyncStatus", CalendarSyncStatus.PENDING.value))))

    @staticmethod
    def _as_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes"}
        return bool(value)
