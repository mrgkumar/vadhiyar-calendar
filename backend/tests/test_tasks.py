from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.auth.models import ApplicationUser
from app.models.enums import EventLifecycleStatus, EventReadinessStatus, Role, TaskRelatedEntityType, TaskStatus
from app.services.users import UserAccessCreate, UserAccessService
from app.repositories.transactional import MutationRequest, RepositoryVersionConflict, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.events import EventCreate, EventService
from app.services.tasks import TaskCreate, TaskService, TaskTargetError
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def test_tasks_support_all_targets_and_explain_waiting_state_without_workflow_engine() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
        timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    service = TaskService(repo)
    created = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.EVENT, related_entity_id=event.event_id,
        title="Confirm fictional client", task_status=TaskStatus.WAITING, is_blocking=True, waiting_on="client confirmation"), request_id=uuid4())
    assert created.task_status is TaskStatus.WAITING
    assert service.list(owner)[0]["WaitingOn"] == "client confirmation"
    standalone = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE, title="Review queue",
        task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    assert standalone.version == 1


def test_task_detail_reuses_authorized_visibility_projection() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    assistant_access = UserAccessService(repo).create(
        owner,
        UserAccessCreate(google_subject="assistant-detail", email="assistant-detail@example.test",
                         display_name="Fictional Assistant", role=Role.ASSISTANT, active=True),
        request_id=uuid4(),
    )
    assistant = ApplicationUser(user_id=assistant_access.user_id, google_subject="assistant-detail",
                                email="assistant-detail@example.test", display_name="Fictional Assistant",
                                role=Role.ASSISTANT, authorization_version=assistant_access.authorization_version)
    other = ApplicationUser(user_id=uuid4(), google_subject="other-detail", email="other-detail@example.test",
                            display_name="Other Fictional Assistant", role=Role.ASSISTANT)
    service = TaskService(repo)
    assigned = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE,
        title="Assigned detail", task_status=TaskStatus.OPEN, is_blocking=False,
        assigned_user_id=assistant.user_id), request_id=uuid4())
    unrelated = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE,
        title="Private admin detail", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    assert service.get(assistant, assigned.task_id)["Title"] == "Assigned detail"
    assert service.get(other, assigned.task_id) is None
    assert service.get(assistant, unrelated.task_id) is None


def test_event_task_mutations_recalculate_readiness_atomically() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
        timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED,
        client_confirmation_status="CONFIRMED"), request_id=uuid4())
    service = TaskService(repo)
    created = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.EVENT, related_entity_id=event.event_id,
        title="Fictional blocking review", task_status=TaskStatus.WAITING, is_blocking=True,
        waiting_on="client confirmation", due_at_utc=datetime(2026, 8, 7, 10, tzinfo=UTC)), request_id=uuid4(),
        now=datetime(2026, 8, 8, 10, tzinfo=UTC))
    row = repo.get_row("Events", event.event_id)
    assert row["ReadinessStatus"] == EventReadinessStatus.AT_RISK.value
    assert any(reason["code"] == "OVERDUE_BLOCKING_TASK" for reason in row["ReadinessReasonJSON"])
    service.update(owner, created.task_id, {"TaskStatus": "DONE"}, expected_version=1, request_id=uuid4(),
                   now=datetime(2026, 8, 8, 10, tzinfo=UTC))
    row = repo.get_row("Events", event.event_id)
    assert row["ReadinessStatus"] == "READY"


def test_task_rejects_missing_target_and_enforces_versioned_archive() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = TaskService(repo)
    with pytest.raises(TaskTargetError):
        service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.CLIENT, title="Invalid", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    created = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE, title="Archive me", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    service.update(owner, created.task_id, {"TaskStatus": "DONE"}, expected_version=1, request_id=uuid4())
    with pytest.raises(RepositoryVersionConflict):
        service.archive(owner, created.task_id, expected_version=1, request_id=uuid4())
    service.archive(owner, created.task_id, expected_version=2, request_id=uuid4())
    assert repo.get_row("Tasks", created.task_id)["DeletedAt"]


def test_assistant_can_update_assigned_progress_but_cannot_archive_task() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    access = UserAccessService(repo).create(
        owner,
        UserAccessCreate(google_subject="assistant-archive", email="assistant-archive@example.test",
                         display_name="Fictional Assistant", role=Role.ASSISTANT, active=True),
        request_id=uuid4(),
    )
    assistant = ApplicationUser(user_id=access.user_id, google_subject="assistant-archive",
                                email="assistant-archive@example.test", display_name="Fictional Assistant",
                                role=Role.ASSISTANT, authorization_version=access.authorization_version)
    task = TaskService(repo).create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE,
        title="Assigned progress", task_status=TaskStatus.OPEN, is_blocking=False,
        assigned_user_id=assistant.user_id), request_id=uuid4())
    TaskService(repo).update(assistant, task.task_id, {"TaskStatus": "DONE"}, expected_version=1, request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        TaskService(repo).archive(assistant, task.task_id, expected_version=2, request_id=uuid4())


def test_assistant_cannot_create_tasks_at_service_boundary() -> None:
    assistant = admin().model_copy(update={"role": Role.ASSISTANT})
    with pytest.raises(PermissionError, match="administrators"):
        TaskService(TransactionalInMemorySheetsRepository()).create(
            assistant, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE,
                                  title="Fictional task", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4(),
        )


def test_task_update_revalidates_changed_target_and_assignee() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    task_service = TaskService(repo)
    task = task_service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE, title="Review", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    with pytest.raises(TaskTargetError, match="related entity was not found"):
        task_service.update(owner, task.task_id, {"RelatedEntityType": "CLIENT", "RelatedEntityID": str(uuid4())}, expected_version=1, request_id=uuid4())
    user = UserAccessService(repo).create(owner, UserAccessCreate(google_subject="inactive-subject", email="inactive@example.test", display_name="Inactive", role=Role.ASSISTANT, active=False), request_id=uuid4())
    with pytest.raises(TaskTargetError, match="inactive"):
        task_service.update(owner, task.task_id, {"AssignedUserID": str(user.user_id)}, expected_version=1, request_id=uuid4())
    assert repo.get_row("Tasks", task.task_id)["RelatedEntityType"] == "NONE"


def test_task_create_replays_before_target_validation() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    service = TaskService(repo)
    request_id = uuid4()
    data = TaskCreate(related_entity_type=TaskRelatedEntityType.NONE, title="Retry task", task_status=TaskStatus.OPEN, is_blocking=False)
    first = service.create(owner, data, request_id=request_id)
    replay = service.create(owner, data, request_id=request_id)
    assert replay.task_id == first.task_id and replay.replayed is True


def test_event_task_update_replays_without_incrementing_event_version_twice() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(client_id=client_id, title="Fictional ceremony",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC),
        timezone="Asia/Kolkata", location="Fictional locality", lifecycle_status=EventLifecycleStatus.CONFIRMED,
        client_confirmation_status="CONFIRMED"), request_id=uuid4())
    service = TaskService(repo)
    task = service.create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.EVENT, related_entity_id=event.event_id,
        title="Fictional task", task_status=TaskStatus.OPEN, is_blocking=False), request_id=uuid4())
    request_id = uuid4()
    first = service.update(owner, task.task_id, {"TaskStatus": "DONE"}, expected_version=1, request_id=request_id)
    event_version = repo.get_row("Events", event.event_id)["Version"]
    replay = service.update(owner, task.task_id, {"TaskStatus": "DONE"}, expected_version=1, request_id=request_id)
    assert first.replayed is False and replay.replayed is True
    assert repo.get_row("Events", event.event_id)["Version"] == event_version


def test_task_rejects_string_false_inactive_assignee() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    user = UserAccessService(repo).create(owner, UserAccessCreate(google_subject="inactive-string", email="inactive-string@example.test", display_name="Fictional Inactive", role=Role.ASSISTANT, active=False), request_id=uuid4())
    # Simulate a Sheets row value after a CSV/manual import has represented the
    # boolean as text rather than a Python bool.
    repo.apply(MutationRequest(request_id=uuid4(), action="fixture.string-active", entity_type="Users", entity_id=user.user_id,
        operation="UPDATE", record={"Active": "FALSE"}, expected_version=1))
    with pytest.raises(TaskTargetError, match="inactive"):
        TaskService(repo).create(owner, TaskCreate(related_entity_type=TaskRelatedEntityType.NONE, title="Invalid assignee",
            task_status=TaskStatus.OPEN, is_blocking=False, assigned_user_id=user.user_id), request_id=uuid4())
