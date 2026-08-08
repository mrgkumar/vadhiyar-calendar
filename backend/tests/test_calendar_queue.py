from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from app.auth.models import ApplicationUser
from app.models.enums import ClientConfirmationStatus, EventLifecycleStatus, Role
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.calendar_queue import CalendarQueueService
from app.services.clients import ClientCreationService
from app.services.events import EventCreate, EventService
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def test_calendar_queue_mutations_are_admin_only_at_service_boundary() -> None:
    service = CalendarQueueService(TransactionalInMemorySheetsRepository())
    assistant = admin().model_copy(update={"role": Role.ASSISTANT})
    with pytest.raises(PermissionError, match="administrators"):
        service.enqueue(assistant, uuid4(), request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.list(assistant)
    with pytest.raises(PermissionError, match="administrators"):
        service.retry(assistant, uuid4(), expected_version=1, request_id=uuid4())


def test_calendar_queue_is_outward_projection_and_retry_is_versioned() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional confirmed ceremony", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status=ClientConfirmationStatus.CONFIRMED, calendar_projection_required=True), request_id=uuid4())
    assert len(repo.list_rows("CalendarSyncQueue")) == 1
    service = CalendarQueueService(repo)
    queued = service.enqueue(owner, event.event_id, request_id=uuid4())
    assert queued is not None and queued.status.value == "PENDING"
    retried = service.retry(owner, queued.queue_id, expected_version=queued.version, request_id=uuid4())
    assert retried.status.value == "RETRY"
    assert repo.get_row("CalendarSyncQueue", queued.queue_id)["EventID"] == str(event.event_id)


def test_calendar_queue_reuses_a_synced_row_for_a_later_projection() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional repeat projection", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status=ClientConfirmationStatus.CONFIRMED, calendar_projection_required=True), request_id=uuid4())
    queued = repo.list_rows("CalendarSyncQueue")[0]
    repo.apply(MutationRequest(request_id=uuid4(), action="seed.calendar.synced", entity_type="CalendarSyncQueue", entity_id=UUID(queued["QueueID"]), operation="UPDATE", record={"Status": "SYNCED", "AttemptCount": 4}, expected_version=queued["Version"]))
    result = CalendarQueueService(repo).enqueue(owner, event.event_id, request_id=uuid4())
    assert result is not None
    rows = repo.list_rows("CalendarSyncQueue")
    assert len(rows) == 1
    assert rows[0]["QueueID"] == queued["QueueID"]
    assert rows[0]["Status"] == "PENDING"
    assert rows[0]["AttemptCount"] == 0
