from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.auth.models import ApplicationUser
from app.calendar.processor import CalendarQueueProcessor
from app.calendar.service import CalendarEvent, CalendarProviderError
from app.models.enums import CalendarSyncStatus, EventLifecycleStatus, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="calendar-processor", email="fixture@example.test", display_name="Fictional Admin", role=Role.ADMIN)


class Provider:
    def __init__(self) -> None:
        self.created = 0
        self.updated = 0
        self.deleted = 0
        self.failure: CalendarProviderError | None = None

    def create(self, event: CalendarEvent) -> str:
        if self.failure: raise self.failure
        self.created += 1
        return "calendar-event-1"

    def update(self, calendar_event_id: str, event: CalendarEvent) -> None:
        if self.failure: raise self.failure
        self.updated += 1

    def delete(self, calendar_event_id: str) -> None:
        if self.failure: raise self.failure
        self.deleted += 1


def rows(repo: TransactionalInMemorySheetsRepository) -> tuple[dict, dict]:
    event_id, queue_id = uuid4(), uuid4()
    event = {"EventID": str(event_id), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL", "OccurrenceOverride": False, "GeneratedFromSeriesVersion": None, "ClientID": str(uuid4()), "EventTypeID": None, "Title": "Fictional ceremony", "StartDateTimeUTC": "2026-08-08T04:30:00+00:00", "EndDateTimeUTC": "2026-08-08T05:30:00+00:00", "Timezone": "Asia/Kolkata", "Location": "Fictional venue", "LocationPending": False, "MapsURL": None, "LifecycleStatus": "CONFIRMED", "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": "NOT_REQUIRED", "CoverageRequired": False, "ReadinessStatus": "READY", "ReadinessReasonJSON": [], "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": None, "InternalNotes": None, "CalendarProjectionRequired": True, "CalendarEventID": None, "CalendarSyncStatus": "PENDING", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    queue = {"QueueID": str(queue_id), "EventID": str(event_id), "Operation": "CREATE", "Status": "PENDING", "AttemptCount": 0, "NextAttemptAt": None, "LastAttemptAt": None, "LastErrorCode": None, "LastErrorMessage": None, "Version": 1, "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    repo.append_rows("Events", [event]); repo.append_rows("CalendarSyncQueue", [queue])
    return event, queue


def test_processor_persists_successful_create_and_projection_id() -> None:
    repo, owner, provider = TransactionalInMemorySheetsRepository(), admin(), Provider()
    event, queue = rows(repo)
    result = CalendarQueueProcessor(repo, provider).process_due(owner, now=datetime(2026, 8, 8, 6, tzinfo=UTC))
    assert result == {"succeeded": 1, "retried": 0, "failed": 0, "skipped": 0}
    assert repo.get_row("CalendarSyncQueue", UUID(queue["QueueID"]))["Status"] == "SYNCED"
    assert repo.get_row("Events", UUID(event["EventID"]))["CalendarEventID"] == "calendar-event-1"


def test_processor_records_retry_backoff_and_final_failure() -> None:
    repo, owner, provider = TransactionalInMemorySheetsRepository(), admin(), Provider()
    event, queue = rows(repo)
    provider.failure = CalendarProviderError("CALENDAR_UNAVAILABLE", "temporary", retryable=True)
    processor = CalendarQueueProcessor(repo, provider, max_attempts=2)
    first = processor.process_due(owner, now=datetime(2026, 8, 8, 6, tzinfo=UTC))
    assert first["retried"] == 1
    updated_queue = repo.get_row("CalendarSyncQueue", UUID(queue["QueueID"]))
    assert updated_queue["Status"] == "RETRY" and updated_queue["AttemptCount"] == 1
    second = processor.process_due(owner, now=datetime(2026, 8, 8, 6, 0, 30, tzinfo=UTC))
    assert second["skipped"] == 1
    due = dict(updated_queue); due["NextAttemptAt"] = "2026-08-08T06:00:00+00:00"
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.make-due", entity_type="CalendarSyncQueue", entity_id=UUID(queue["QueueID"]), operation="UPDATE", record={"NextAttemptAt": due["NextAttemptAt"]}, expected_version=updated_queue["Version"]))
    final = processor.process_due(owner, now=datetime(2026, 8, 8, 6, 2, tzinfo=UTC))
    assert final["failed"] == 1
    assert repo.get_row("Events", UUID(event["EventID"]))["CalendarSyncStatus"] == "FAILED"
