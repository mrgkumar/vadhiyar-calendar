from __future__ import annotations

from datetime import UTC, datetime
from typing import Iterable

from app.domain.entities import (
    MATERIAL_EVENT_FIELDS, AssignmentState, CeremonyState, CoverageResult,
    MaterialChangeResult, OperationalRisk, ReadinessReason, ReadinessResult, TaskState,
)
from app.models.enums import (
    AssistantCoverageStatus, AssignmentStatus, ClientConfirmationStatus,
    EventLifecycleStatus, EventReadinessStatus, OperationalConflictSeverity,
    OperationalConflictStatus, TaskStatus,
)


def derive_coverage(event: CeremonyState) -> CoverageResult:
    if not event.coverage_required:
        return CoverageResult(status=AssistantCoverageStatus.NOT_REQUIRED)
    if not event.assignments:
        return CoverageResult(status=AssistantCoverageStatus.UNASSIGNED, reasons=[ReadinessReason(code="ASSIGNMENT_UNASSIGNED", explanation="Required assistant coverage has no assignment.")])
    if any(assignment.status is AssignmentStatus.UNAVAILABLE for assignment in event.assignments):
        return CoverageResult(status=AssistantCoverageStatus.AT_RISK, reasons=[ReadinessReason(code="ASSIGNMENT_COVERAGE_AT_RISK", explanation="A required assistant is unavailable.")])
    if any(assignment.status is AssignmentStatus.NEEDS_CLARIFICATION for assignment in event.assignments):
        return CoverageResult(status=AssistantCoverageStatus.AT_RISK, reasons=[ReadinessReason(code="ASSIGNMENT_COVERAGE_AT_RISK", explanation="An assigned assistant needs clarification.")])
    if any(assignment.status is AssignmentStatus.PENDING for assignment in event.assignments):
        return CoverageResult(status=AssistantCoverageStatus.PENDING, reasons=[ReadinessReason(code="ASSIGNMENT_CONFIRMATION_PENDING", explanation="An assigned assistant has not confirmed the assignment.")])
    return CoverageResult(status=AssistantCoverageStatus.CONFIRMED)


def _reason(code: str, explanation: str) -> ReadinessReason:
    return ReadinessReason(code=code, explanation=explanation)


def derive_readiness(event: CeremonyState, now: datetime | None = None) -> ReadinessResult:
    now = now or datetime.now(UTC)
    if event.lifecycle_status is not EventLifecycleStatus.CONFIRMED:
        return ReadinessResult(status=EventReadinessStatus.NOT_EVALUATED, reasons=[_reason("LIFECYCLE_NOT_CONFIRMED", "The ceremony lifecycle is not CONFIRMED.")])

    incomplete: list[ReadinessReason] = []
    if event.end_datetime_utc is None or event.end_datetime_utc <= event.start_datetime_utc:
        incomplete.append(_reason("DURATION_PENDING", "A valid ceremony duration or end time is required."))
    if not event.location and not event.location_pending:
        incomplete.append(_reason("LOCATION_PENDING", "A ceremony location is required or must be explicitly marked pending."))
    if incomplete:
        return ReadinessResult(status=EventReadinessStatus.INCOMPLETE, reasons=incomplete)

    at_risk: list[ReadinessReason] = []
    if event.client_confirmation_status is not ClientConfirmationStatus.CONFIRMED:
        code = "CLIENT_FOLLOW_UP_REQUIRED" if event.client_confirmation_status is ClientConfirmationStatus.NEEDS_FOLLOW_UP else "CLIENT_CONFIRMATION_PENDING"
        at_risk.append(_reason(code, "Client confirmation is not CONFIRMED for the current ceremony details."))
    coverage = derive_coverage(event)
    if coverage.status in {AssistantCoverageStatus.UNASSIGNED, AssistantCoverageStatus.PENDING, AssistantCoverageStatus.AT_RISK}:
        at_risk.extend(coverage.reasons)
    for task in event.tasks:
        if task.is_blocking and task.due_at_utc and task.due_at_utc < now and task.task_status not in {TaskStatus.DONE, TaskStatus.CANCELLED}:
            at_risk.append(_reason("OVERDUE_BLOCKING_TASK", f"Blocking task '{task.title}' is overdue."))
    for risk in event.operational_risks:
        if risk.status is OperationalConflictStatus.OPEN and risk.severity is OperationalConflictSeverity.CRITICAL:
            at_risk.append(_reason("OPEN_CRITICAL_OPERATIONAL_CONFLICT", risk.reason_text))
    if at_risk:
        return ReadinessResult(status=EventReadinessStatus.AT_RISK, reasons=at_risk)
    return ReadinessResult(status=EventReadinessStatus.READY)


def apply_material_change(event: CeremonyState, changed_fields: Iterable[str]) -> MaterialChangeResult:
    changed = set(changed_fields)
    material = changed & MATERIAL_EVENT_FIELDS
    if event.lifecycle_status is EventLifecycleStatus.CONFIRMED and material:
        return MaterialChangeResult(
            version=event.version + 1,
            client_confirmation_status=ClientConfirmationStatus.NEEDS_FOLLOW_UP,
            calendar_projection_required=True,
            follow_up_suggested=True,
            changed_fields=material,
        )
    return MaterialChangeResult(
        version=event.version + (1 if changed else 0),
        client_confirmation_status=event.client_confirmation_status,
        calendar_projection_required=event.calendar_projection_required,
        follow_up_suggested=False,
        changed_fields=material,
    )
