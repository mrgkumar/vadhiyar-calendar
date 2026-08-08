from datetime import UTC, datetime
from uuid import UUID, uuid4
import pytest

from app.auth.models import ApplicationUser
from app.models.enums import EventLifecycleStatus, OperationalConflictSeverity, OperationalConflictStatus, OperationalConflictType, Role
from app.repositories.transactional import IdempotencyConflict, MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.conflicts import ConflictService
from app.services.events import EventCreate, EventService
from app.tests_support import client_create_input


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def assistant() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="assistant", email="assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT)


def test_conflict_mutations_are_admin_only_at_service_boundary() -> None:
    service = ConflictService(TransactionalInMemorySheetsRepository())
    with pytest.raises(PermissionError, match="administrators"):
        service.recalculate(assistant(), request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.update_status(assistant(), uuid4(), OperationalConflictStatus.RESOLVED,
                              expected_version=1, request_id=uuid4())


def test_internal_conflict_recalculation_is_available_to_authorized_mutation_seams() -> None:
    service = ConflictService(TransactionalInMemorySheetsRepository())
    result = service.recalculate_internal(assistant(), request_id=uuid4())
    assert result["evaluatedEvents"] == 0


def test_recalculate_materializes_deduplicated_operational_overlap_and_status_update() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    first = service.create(owner, EventCreate(client_id=client_id, title="Fictional first", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    second = service.create(owner, EventCreate(client_id=client_id, title="Fictional second", start_datetime_utc=datetime(2026, 8, 8, 10, 30, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, 30, tzinfo=UTC), timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    colleague_id = uuid4()
    for event_id in (first.event_id, second.event_id):
        repo.append_rows("EventAssignments", [{"AssignmentID": str(uuid4()), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "2026-08-01T00:00:00+00:00", "RespondedAt": "2026-08-01T00:00:00+00:00", "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    repo.append_rows("ConflictRules", [{"RuleID": str(uuid4()), "Name": "Assignment overlap", "ConflictType": OperationalConflictType.ASSIGNMENT_OVERLAP.value, "Enabled": True, "ThresholdMinutes": 0, "ConfigJSON": {}, "SortOrder": 1, "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    conflicts = ConflictService(repo)
    recalculate_request = uuid4()
    summary = conflicts.recalculate(owner, request_id=recalculate_request)
    assert summary["activeConflicts"] == 1
    assert len(repo.list_rows("DetectedConflicts")) == 1
    conflicts.recalculate(owner, request_id=recalculate_request)
    conflict_id = UUID(repo.list_rows("DetectedConflicts")[0]["ConflictID"])
    updated = conflicts.update_status(owner, conflict_id, OperationalConflictStatus.ACKNOWLEDGED, expected_version=1, request_id=uuid4())
    assert updated.conflict_status is OperationalConflictStatus.ACKNOWLEDGED
    conflicts.recalculate(owner, request_id=uuid4())
    assert len(repo.list_rows("DetectedConflicts")) == 1


def test_recalculate_retry_conflicts_when_rule_input_changes() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event_service = EventService(repo)
    first = event_service.create(owner, EventCreate(client_id=client_id, title="Fictional first", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    second = event_service.create(owner, EventCreate(client_id=client_id, title="Fictional second", start_datetime_utc=datetime(2026, 8, 8, 10, 30, tzinfo=UTC), end_datetime_utc=datetime(2026, 8, 8, 11, 30, tzinfo=UTC), timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE), request_id=uuid4())
    colleague_id = uuid4()
    for event_id in (first.event_id, second.event_id):
        repo.append_rows("EventAssignments", [{"AssignmentID": str(uuid4()), "EventID": str(event_id), "ColleagueID": str(colleague_id), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "2026-08-01T00:00:00+00:00", "RespondedAt": "2026-08-01T00:00:00+00:00", "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    rule_id = uuid4()
    repo.append_rows("ConflictRules", [{"RuleID": str(rule_id), "Name": "Assignment overlap", "ConflictType": OperationalConflictType.ASSIGNMENT_OVERLAP.value, "Enabled": True, "ThresholdMinutes": 0, "ConfigJSON": {}, "SortOrder": 1, "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    service = ConflictService(repo)
    request_id = uuid4()
    service.recalculate(owner, request_id=request_id)
    repo.apply(MutationRequest(request_id=uuid4(), user_id=owner.user_id, action="fixture.rule-update", entity_type="ConflictRules", entity_id=rule_id, operation="UPDATE", record={"ThresholdMinutes": 10}, expected_version=1))
    with pytest.raises(IdempotencyConflict):
        service.recalculate(owner, request_id=request_id)


def test_recalculate_uses_event_coverage_requirement_even_without_assignments() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(
        client_id=client_id, title="Fictional coverage-required event",
        start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata",
        lifecycle_status=EventLifecycleStatus.TENTATIVE, coverage_required=True,
    ), request_id=uuid4())
    repo.append_rows("ConflictRules", [{"RuleID": str(uuid4()), "Name": "Coverage gap", "ConflictType": OperationalConflictType.COVERAGE_GAP.value,
        "Enabled": True, "ThresholdMinutes": 0, "ConfigJSON": {}, "SortOrder": 1, "Version": 1,
        "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])

    summary = ConflictService(repo).recalculate(owner, request_id=uuid4())
    assert summary["activeConflicts"] == 1
    assert repo.list_rows("DetectedConflicts")[0]["ReasonCode"] == "COVERAGE_GAP"


def test_critical_conflict_recalculation_updates_event_readiness_reasons() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    event = EventService(repo).create(owner, EventCreate(
        client_id=client_id, title="Fictional risk event", start_datetime_utc=datetime(2026, 8, 8, 10, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality",
        lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED"), request_id=uuid4())
    repo.append_rows("ConflictRules", [{"RuleID": str(uuid4()), "Name": "Fictional critical buffer", "ConflictType": OperationalConflictType.TIME_BUFFER.value,
        "Enabled": True, "ThresholdMinutes": 60, "ConfigJSON": {}, "SortOrder": 1, "Version": 1,
        "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    # A single-event setup does not produce a buffer conflict; use a second
    # event and shared lead assignments to create a deterministic critical risk.
    second = EventService(repo).create(owner, EventCreate(
        client_id=client_id, title="Fictional adjacent event", start_datetime_utc=datetime(2026, 8, 8, 10, 30, tzinfo=UTC),
        end_datetime_utc=datetime(2026, 8, 8, 11, 30, tzinfo=UTC), timezone="Asia/Kolkata", location="Fictional locality",
        lifecycle_status=EventLifecycleStatus.CONFIRMED, client_confirmation_status="CONFIRMED"), request_id=uuid4())
    colleague = uuid4()
    for item in (event, second):
        repo.append_rows("EventAssignments", [{"AssignmentID": str(uuid4()), "EventID": str(item.event_id), "ColleagueID": str(colleague), "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "AssistantNote": None, "AssignedAt": "2026-08-01T00:00:00+00:00", "RespondedAt": "2026-08-01T00:00:00+00:00", "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    repo.append_rows("ConflictRules", [{"RuleID": str(uuid4()), "Name": "Fictional assignment overlap", "ConflictType": OperationalConflictType.ASSIGNMENT_OVERLAP.value,
        "Enabled": True, "ThresholdMinutes": 0, "ConfigJSON": {"severity": OperationalConflictSeverity.CRITICAL.value}, "SortOrder": 2, "Version": 1,
        "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id), "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None}])
    summary = ConflictService(repo).recalculate(owner, request_id=uuid4())
    assert summary["activeConflicts"] == 1
    updated = repo.get_row("Events", event.event_id)
    assert updated["ReadinessStatus"] == "AT_RISK"
    assert any(reason["code"] == "OPEN_CRITICAL_OPERATIONAL_CONFLICT" for reason in updated["ReadinessReasonJSON"])
    related = repo.get_row("Events", second.event_id)
    assert related["ReadinessStatus"] == "AT_RISK"
    assert any(reason["code"] == "OPEN_CRITICAL_OPERATIONAL_CONFLICT" for reason in related["ReadinessReasonJSON"])


def test_internal_recalculation_scopes_assistant_trigger_to_affected_events() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), admin()
    client_id = ClientCreationService(repo).create(client_create_input(), request_id=uuid4()).client_id
    service = EventService(repo)
    windows = [(10, 11), (10, 30, 11, 30), (14, 15), (14, 30, 15, 30)]
    events = []
    for index, window in enumerate(windows):
        start_hour, start_minute, *end = window
        end_hour, end_minute = (end or [start_hour + 1, start_minute])
        events.append(service.create(owner, EventCreate(
            client_id=client_id, title=f"Fictional scoped event {index}",
            start_datetime_utc=datetime(2026, 8, 8, start_hour, start_minute, tzinfo=UTC),
            end_datetime_utc=datetime(2026, 8, 8, end_hour, end_minute, tzinfo=UTC),
            timezone="Asia/Kolkata", lifecycle_status=EventLifecycleStatus.TENTATIVE,
        ), request_id=uuid4()))
    colleague_id = uuid4()
    for item in events:
        repo.append_rows("EventAssignments", [{
            "AssignmentID": str(uuid4()), "EventID": str(item.event_id), "ColleagueID": str(colleague_id),
            "AssignedRole": "ASSISTANT", "AssignmentStatus": "CONFIRMED", "AssistantNote": None,
            "AssignedAt": "2026-08-01T00:00:00+00:00", "RespondedAt": "2026-08-01T00:00:00+00:00",
            "Version": 1, "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id),
            "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None,
        }])
    repo.append_rows("ConflictRules", [{
        "RuleID": str(uuid4()), "Name": "Scoped overlap", "ConflictType": OperationalConflictType.ASSIGNMENT_OVERLAP.value,
        "Enabled": True, "ThresholdMinutes": 0, "ConfigJSON": {}, "SortOrder": 1, "Version": 1,
        "CreatedAt": "2026-08-01T00:00:00+00:00", "CreatedBy": str(owner.user_id),
        "UpdatedAt": "2026-08-01T00:00:00+00:00", "UpdatedBy": str(owner.user_id), "DeletedAt": None,
    }])
    conflicts = ConflictService(repo)
    conflicts.recalculate(owner, request_id=uuid4())
    before = {row["ConflictID"]: int(row["Version"]) for row in repo.list_rows("DetectedConflicts")}
    assert len(before) == 2

    conflicts.recalculate_internal(assistant(), request_id=uuid4(), event_ids={events[0].event_id})

    after = {row["ConflictID"]: int(row["Version"]) for row in repo.list_rows("DetectedConflicts")}
    assert set(after) == set(before)
    distant_ids = {str(events[2].event_id), str(events[3].event_id)}
    untouched = next(row for row in repo.list_rows("DetectedConflicts")
                     if {str(row["EventID"]), str(row["RelatedEventID"])} == distant_ids)
    assert after[untouched["ConflictID"]] == before[untouched["ConflictID"]]
