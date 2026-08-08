from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.models.enums import CalendarQueueOperation, CalendarSyncStatus, EventLifecycleStatus
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository


class CalendarQueueResult(BaseModel):
    queue_id: UUID
    version: int
    status: CalendarSyncStatus
    replayed: bool = False


class CalendarQueueNotFoundError(KeyError):
    pass


class CalendarQueueService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        self._require_admin(user)
        return [dict(row) for row in self.repository.list_rows("CalendarSyncQueue") if not row.get("DeletedAt")]

    def enqueue(self, user: ApplicationUser, event_id: UUID, *, request_id: UUID, now: datetime | None = None) -> CalendarQueueResult | None:
        self._require_admin(user)
        event = self.repository.get_row("Events", event_id)
        if event is None or event.get("DeletedAt"): raise CalendarQueueNotFoundError(event_id)
        if event.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value and event.get("CalendarProjectionRequired"):
            operation = CalendarQueueOperation.UPDATE.value if event.get("CalendarEventID") else CalendarQueueOperation.CREATE.value
        elif event.get("CalendarEventID"):
            operation = CalendarQueueOperation.DELETE.value
        else:
            return None
        # Reuse the durable per-event queue row even after SYNCED/FAILED. A
        # deterministic QueueID must not be recreated after a prior projection.
        existing = next((row for row in self.repository.list_rows("CalendarSyncQueue")
                         if str(row.get("EventID")) == str(event_id) and not row.get("DeletedAt")), None)
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        if existing:
            result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email, action="calendar.enqueue", entity_type="CalendarSyncQueue", entity_id=UUID(str(existing["QueueID"])), operation="UPDATE", record={"Operation": operation, "Status": CalendarSyncStatus.PENDING.value, "AttemptCount": 0, "NextAttemptAt": timestamp, "LastAttemptAt": None, "LastErrorCode": None, "LastErrorMessage": None}, expected_version=int(existing["Version"])), now=now)
        else:
            queue_id = uuid5(NAMESPACE_URL, f"vadhiyar/calendar-queue/{request_id}")
            record = {"QueueID": str(queue_id), "EventID": str(event_id), "Operation": operation, "Status": CalendarSyncStatus.PENDING.value, "AttemptCount": 0, "NextAttemptAt": timestamp, "LastAttemptAt": None, "LastErrorCode": None, "LastErrorMessage": None, "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None}
            result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email, action="calendar.enqueue", entity_type="CalendarSyncQueue", entity_id=queue_id, operation="CREATE", record=record), now=now)
        return CalendarQueueResult(queue_id=result.entity_id, version=result.version, status=CalendarSyncStatus(str(result.record["Status"])), replayed=result.replayed)

    def retry(self, user: ApplicationUser, queue_id: UUID, *, expected_version: int, request_id: UUID, now: datetime | None = None) -> CalendarQueueResult:
        self._require_admin(user)
        row = self.repository.get_row("CalendarSyncQueue", queue_id)
        if row is None or row.get("DeletedAt"): raise CalendarQueueNotFoundError(queue_id)
        result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email, action="calendar.retry", entity_type="CalendarSyncQueue", entity_id=queue_id, operation="UPDATE", record={"Status": CalendarSyncStatus.RETRY.value, "NextAttemptAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat()}, expected_version=expected_version), now=now)
        return CalendarQueueResult(queue_id=queue_id, version=result.version, status=CalendarSyncStatus.RETRY, replayed=result.replayed)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate Calendar queue records")


class CalendarQueueServiceUnavailable(RuntimeError):
    pass


class UnavailableCalendarQueueService:
    def list(self, *args, **kwargs): raise CalendarQueueServiceUnavailable("authoritative calendar queue repository is not configured")
    def enqueue(self, *args, **kwargs): raise CalendarQueueServiceUnavailable("authoritative calendar queue repository is not configured")
    def retry(self, *args, **kwargs): raise CalendarQueueServiceUnavailable("authoritative calendar queue repository is not configured")
