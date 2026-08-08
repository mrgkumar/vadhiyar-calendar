from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.domain.entities import AssignmentState, CeremonyState, ClientCreateInput, ContactInput, OperationalRisk, TaskState
from app.domain.state import apply_material_change, derive_coverage, derive_readiness
from app.models.enums import (
    AssistantCoverageStatus, AssignmentStatus, ClientConfirmationStatus, ContactType,
    EventLifecycleStatus, EventReadinessStatus, OperationalConflictSeverity,
    OperationalConflictStatus, OperationalConflictType, RecordState, TaskRelatedEntityType, TaskStatus,
)

NOW = datetime(2026, 8, 7, 10, 0, tzinfo=UTC)


def event(**overrides: object) -> CeremonyState:
    values: dict[str, object] = {
        "lifecycle_status": EventLifecycleStatus.CONFIRMED,
        "client_confirmation_status": ClientConfirmationStatus.CONFIRMED,
        "start_datetime_utc": NOW,
        "end_datetime_utc": NOW + timedelta(hours=2),
        "location": "Fictional venue",
        "coverage_required": False,
    }
    values.update(overrides)
    return CeremonyState(**values)


def test_client_requires_name_and_usable_phone() -> None:
    with pytest.raises(ValueError, match="display_name or family_name"):
        ClientCreateInput(record_state=RecordState.ACTIVE, contacts=[ContactInput(contact_type=ContactType.PHONE, contact_value="9999999999")])
    client = ClientCreateInput(
        family_name="Fictional Family", record_state=RecordState.ACTIVE,
        contacts=[ContactInput(contact_type=ContactType.PHONE, contact_value="99999 99999", is_primary=True)],
    )
    assert client.contacts[0].contact_value == "+9999999999"


def test_coverage_is_independent_from_lifecycle_and_confirmation() -> None:
    assignment = AssignmentState(assignment_id=uuid4(), colleague_id=uuid4(), status=AssignmentStatus.PENDING, assigned_role="Assistant")
    result = derive_coverage(event(coverage_required=True, assignments=[assignment]))
    assert result.status is AssistantCoverageStatus.PENDING


def test_explicit_not_required_is_distinct_from_required_without_assignment() -> None:
    assert derive_coverage(event(coverage_required=False)).status is AssistantCoverageStatus.NOT_REQUIRED
    required = derive_coverage(event(coverage_required=True))
    assert required.status is AssistantCoverageStatus.UNASSIGNED
    assert required.reasons[0].code == "ASSIGNMENT_UNASSIGNED"


def test_confirmed_event_with_pending_client_and_assistant_is_at_risk_with_reasons() -> None:
    assignment = AssignmentState(assignment_id=uuid4(), colleague_id=uuid4(), status=AssignmentStatus.PENDING, assigned_role="Assistant")
    result = derive_readiness(event(client_confirmation_status=ClientConfirmationStatus.PENDING, coverage_required=True, assignments=[assignment]), now=NOW)
    assert result.status is EventReadinessStatus.AT_RISK
    assert {reason.code for reason in result.reasons} == {"CLIENT_CONFIRMATION_PENDING", "ASSIGNMENT_CONFIRMATION_PENDING"}
    assert all(reason.explanation for reason in result.reasons)


def test_confirmed_event_missing_location_is_incomplete() -> None:
    result = derive_readiness(event(location=None), now=NOW)
    assert result.status is EventReadinessStatus.INCOMPLETE
    assert result.reasons[0].code == "LOCATION_PENDING"


def test_non_blocking_task_does_not_make_ready_event_at_risk() -> None:
    task = TaskState(task_id=uuid4(), related_entity_type=TaskRelatedEntityType.EVENT, related_entity_id=uuid4(), title="Optional note", task_status=TaskStatus.OPEN, is_blocking=False, due_at_utc=NOW - timedelta(days=1))
    assert derive_readiness(event(tasks=[task]), now=NOW).status is EventReadinessStatus.READY


def test_blocking_overdue_task_and_critical_operational_risk_are_explainable() -> None:
    task = TaskState(task_id=uuid4(), related_entity_type=TaskRelatedEntityType.EVENT, related_entity_id=uuid4(), title="Confirm access", task_status=TaskStatus.OPEN, is_blocking=True, due_at_utc=NOW - timedelta(minutes=1))
    risk = OperationalRisk(conflict_id=uuid4(), conflict_type=OperationalConflictType.TIME_BUFFER, severity=OperationalConflictSeverity.CRITICAL, reason_code="TIME_BUFFER", reason_text="Fictional assistant has insufficient travel buffer.", suggested_action="Review the assignment.", status=OperationalConflictStatus.OPEN)
    result = derive_readiness(event(tasks=[task], operational_risks=[risk]), now=NOW)
    assert result.status is EventReadinessStatus.AT_RISK
    assert {reason.code for reason in result.reasons} == {"OVERDUE_BLOCKING_TASK", "OPEN_CRITICAL_OPERATIONAL_CONFLICT"}


def test_material_change_increments_version_and_requires_follow_up_without_messaging() -> None:
    result = apply_material_change(event(version=6), {"location", "start_datetime_utc"})
    assert result.version == 7
    assert result.client_confirmation_status is ClientConfirmationStatus.NEEDS_FOLLOW_UP
    assert result.calendar_projection_required is True
    assert result.follow_up_suggested is True
