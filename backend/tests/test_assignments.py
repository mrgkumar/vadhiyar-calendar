from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.auth.models import ApplicationUser
from app.models.enums import AssignmentStatus, EventLifecycleStatus, RecordState, Role
from app.repositories.transactional import RepositoryVersionConflict, TransactionalInMemorySheetsRepository
from app.services.assignments import (AssignmentCreate, AssignmentDuplicateError, AssignmentMutationValidationError,
                                       AssignmentService)
from app.services.clients import ClientCreationService
from app.services.colleagues import ColleagueCreate, ColleagueMutationService
from app.services.events import EventCreate, EventService
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def assistant(colleague_id=None) -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="assistant", email="assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT, colleague_id=colleague_id)


def setup_event(repo, owner):
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    return EventService(repo).create(owner, EventCreate(
        client_id=client_id, title="Fictional ceremony", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality",
        lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED", coverage_required=True), request_id=uuid4())


def test_assignment_recalculates_event_coverage_and_readiness_atomically() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    pending = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                               assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    assert pending.coverage_status.value == "PENDING"
    assert pending.readiness_status.value == "AT_RISK"
    assert repo.get_row("Events", event.event_id)["Version"] == 2
    confirmed = service.update(owner, pending.assignment_id, {"AssignmentStatus": "CONFIRMED"}, expected_version=1, request_id=uuid4())
    assert confirmed.coverage_status.value == "CONFIRMED"
    assert confirmed.readiness_status.value == "READY"
    assert repo.get_row("Events", event.event_id)["Version"] == 3


def test_assignment_mutations_trigger_operational_conflict_recalculation() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())

    class SpyConflictService:
        def __init__(self) -> None:
            self.requests: list = []

        def recalculate(self, user, *, request_id, now=None):
            self.requests.append(request_id)
            return {"evaluatedEvents": 0, "activeConflicts": 0, "materializedChanges": 0}

    spy = SpyConflictService()
    service = AssignmentService(repo, conflict_service=spy)
    created = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
        assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    service.update(owner, created.assignment_id, {"AssignmentStatus": "CONFIRMED"}, expected_version=1, request_id=uuid4())
    assert len(spy.requests) == 2


def test_assignment_uniqueness_and_optimistic_version_are_enforced() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    created = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                              assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    with pytest.raises(AssignmentDuplicateError):
        service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                             assigned_role="LEAD", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    with pytest.raises(RepositoryVersionConflict):
        service.update(owner, created.assignment_id, {"AssignmentStatus": "CONFIRMED"}, expected_version=1, request_id=uuid4())
        service.update(owner, created.assignment_id, {"AssignmentStatus": "COMPLETED"}, expected_version=1, request_id=uuid4())


def test_assistant_can_list_and_update_only_owned_assignment() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    created = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                              assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    own = assistant(colleague.colleague_id)
    assert len(service.list(own)) == 1
    updated = service.update(own, created.assignment_id, {"AssignmentStatus": "CONFIRMED", "AssistantNote": "Fictional note"},
                             expected_version=1, request_id=uuid4())
    assert updated.assignment_status is AssignmentStatus.CONFIRMED
    with pytest.raises(PermissionError):
        service.update(own, created.assignment_id, {"AssignedRole": "LEAD"}, expected_version=2, request_id=uuid4())
    with pytest.raises(PermissionError):
        service.update(assistant(uuid4()), created.assignment_id, {"AssignmentStatus": "COMPLETED"}, expected_version=2, request_id=uuid4())


def test_assistant_cannot_create_assignment() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        AssignmentService(repo).create(assistant(colleague.colleague_id), AssignmentCreate(
            event_id=event.event_id, colleague_id=colleague.colleague_id, assigned_role="ASSISTANT",
            assignment_status=AssignmentStatus.PENDING), request_id=uuid4())


def test_assignment_service_rejects_structural_and_empty_updates() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Protected Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    created = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                              assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())

    with pytest.raises(AssignmentMutationValidationError, match="unsupported assignment fields"):
        service.update(owner, created.assignment_id, {"ColleagueID": str(uuid4())}, expected_version=1, request_id=uuid4())
    with pytest.raises(AssignmentMutationValidationError, match="at least one"):
        service.update(owner, created.assignment_id, {}, expected_version=1, request_id=uuid4())
    with pytest.raises(AssignmentMutationValidationError, match="invalid assignment status"):
        service.update(owner, created.assignment_id, {"AssignmentStatus": "NOT_A_STATUS"}, expected_version=1, request_id=uuid4())

    row = repo.get_row("EventAssignments", created.assignment_id)
    assert row is not None and row["ColleagueID"] == str(colleague.colleague_id)


def test_admin_can_update_assignment_role_without_collapsing_assignment_status() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Fictional Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    created = service.create(owner, AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                              assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING), request_id=uuid4())
    updated = service.update(owner, created.assignment_id, {"AssignedRole": "LEAD"}, expected_version=1, request_id=uuid4())
    row = repo.get_row("EventAssignments", created.assignment_id)
    assert updated.assignment_status is AssignmentStatus.PENDING
    assert row is not None and row["AssignedRole"] == "LEAD"


def test_assignment_create_replays_before_uniqueness_validation() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    event = setup_event(repo, owner)
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Retry Purohit", record_state=RecordState.ACTIVE), request_id=uuid4())
    service = AssignmentService(repo)
    request_id = uuid4()
    data = AssignmentCreate(event_id=event.event_id, colleague_id=colleague.colleague_id,
                             assigned_role="ASSISTANT", assignment_status=AssignmentStatus.PENDING)
    first = service.create(owner, data, request_id=request_id)
    replay = service.create(owner, data, request_id=request_id)
    assert replay.assignment_id == first.assignment_id and replay.replayed is True
