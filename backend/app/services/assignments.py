from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import can_update_assignment, is_admin
from app.domain.state import derive_coverage, derive_readiness
from app.models.enums import AssignmentStatus, AssistantCoverageStatus, EventReadinessStatus
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.events import EventService, EventNotFoundError


class AssignmentCreate(BaseModel):
    event_id: UUID
    colleague_id: UUID
    assigned_role: str = Field(min_length=1)
    assignment_status: AssignmentStatus
    assistant_note: str | None = None


class AssignmentMutationResult(BaseModel):
    assignment_id: UUID
    version: int
    assignment_status: AssignmentStatus
    coverage_status: AssistantCoverageStatus
    readiness_status: EventReadinessStatus
    readiness_reasons: list[dict[str, str]]
    replayed: bool = False


class AssignmentRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...
    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...
    def apply_batch(self, requests: list[MutationRequest], *, now: datetime | None = None): ...
    def get_processed(self, request_id: UUID): ...


class AssignmentNotFoundError(KeyError):
    pass


class AssignmentDuplicateError(ValueError):
    pass


class AssignmentMutationValidationError(ValueError):
    pass


class AssignmentService:
    def __init__(self, repository: AssignmentRepository, conflict_service=None) -> None:
        self.repository = repository
        self.events = EventService(repository, conflict_service=conflict_service)

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        rows = [row for row in self.repository.list_rows("EventAssignments") if not row.get("DeletedAt")]
        if user.role.value == "ASSISTANT":
            rows = [row for row in rows if str(row.get("ColleagueID")) == str(user.colleague_id)]
        return rows

    def create(self, user: ApplicationUser, data: AssignmentCreate, *, request_id: UUID,
               now: datetime | None = None) -> AssignmentMutationResult:
        if not is_admin(user):
            raise PermissionError("only administrators may create assignments")
        assignment_id = uuid5(NAMESPACE_URL, f"vadhiyar/assignment/{request_id}")
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        assignment = {
            "AssignmentID": str(assignment_id), "EventID": str(data.event_id), "ColleagueID": str(data.colleague_id),
            "AssignedRole": data.assigned_role, "AssignmentStatus": data.assignment_status.value,
            "AssistantNote": data.assistant_note, "AssignedAt": timestamp,
            "RespondedAt": timestamp if data.assignment_status is not AssignmentStatus.PENDING else None,
            "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id),
            "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
        }
        assignment_request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="assignment.create", entity_type="EventAssignments", entity_id=assignment_id,
            operation="CREATE", record=assignment)
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply_batch([assignment_request], now=now)[0]
            self.events.recalculate_conflicts(user, request_id=request_id, now=now, event_ids={data.event_id})
            current_event = self.repository.get_row("Events", data.event_id)
            return self._result(result.record, current_event, replayed=result.replayed)
        event = self.repository.get_row("Events", data.event_id)
        colleague = self.repository.get_row("Colleagues", data.colleague_id)
        if event is None or event.get("DeletedAt"):
            raise EventNotFoundError(data.event_id)
        if colleague is None or colleague.get("DeletedAt"):
            raise AssignmentNotFoundError(data.colleague_id)
        self._ensure_unique(data.event_id, data.colleague_id)
        event_patch, coverage, readiness = self._derived_event_patch(event, [*self._event_assignments(data.event_id), assignment], now=now)
        results = self.repository.apply_batch([
            assignment_request,
            self._event_recalculation_request(user, data.event_id, event_patch, int(event["Version"]), request_id),
        ], now=now)
        result = results[0]
        self.events.recalculate_conflicts(user, request_id=request_id, now=now, event_ids={data.event_id})
        current_event = self.repository.get_row("Events", data.event_id)
        return AssignmentMutationResult(assignment_id=assignment_id, version=result.version,
                                        assignment_status=data.assignment_status,
                                        coverage_status=AssistantCoverageStatus(str(current_event.get("AssistantCoverageStatus", coverage.status.value))) if current_event else coverage.status,
                                        readiness_status=EventReadinessStatus(str(current_event.get("ReadinessStatus", readiness.status.value))) if current_event else readiness.status,
                                        readiness_reasons=current_event.get("ReadinessReasonJSON", [reason.model_dump() for reason in readiness.reasons]) if current_event else [reason.model_dump() for reason in readiness.reasons],
                                        replayed=result.replayed)

    def update(self, user: ApplicationUser, assignment_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> AssignmentMutationResult:
        existing = self.repository.get_row("EventAssignments", assignment_id)
        if existing is None or existing.get("DeletedAt"):
            raise AssignmentNotFoundError(assignment_id)
        if not can_update_assignment(user, {"colleague_id": existing.get("ColleagueID")}):
            raise PermissionError("assignment is not owned by the current assistant")
        if not is_admin(user) and "AssignedRole" in patch:
            raise PermissionError("assistants cannot change assignment structure")
        allowed_fields = {"AssignmentStatus", "AssistantNote"}
        if is_admin(user):
            allowed_fields.add("AssignedRole")
        unsupported_fields = set(patch) - allowed_fields
        if unsupported_fields:
            raise AssignmentMutationValidationError(
                f"unsupported assignment fields: {', '.join(sorted(unsupported_fields))}"
            )
        if not patch:
            raise AssignmentMutationValidationError("assignment update requires at least one editable field")
        patch = dict(patch)
        if "AssignmentStatus" in patch:
            try:
                patch["AssignmentStatus"] = AssignmentStatus(str(patch["AssignmentStatus"])).value
            except ValueError as error:
                raise AssignmentMutationValidationError("invalid assignment status") from error
        if "AssignedRole" in patch:
            if not isinstance(patch["AssignedRole"], str) or not patch["AssignedRole"].strip():
                raise AssignmentMutationValidationError("assigned role must not be empty")
            patch["AssignedRole"] = patch["AssignedRole"].strip()
        merged = dict(existing)
        merged.update(patch)
        if "AssignmentStatus" in patch and patch["AssignmentStatus"] != existing["AssignmentStatus"]:
            merged["RespondedAt"] = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        event = self.repository.get_row("Events", UUID(str(existing["EventID"])))
        if event is None or event.get("DeletedAt"):
            raise EventNotFoundError(existing["EventID"])
        assignment_rows = [merged if str(row.get("AssignmentID")) == str(assignment_id) else row
                           for row in self._event_assignments(UUID(str(existing["EventID"]))) ]
        event_patch, coverage, readiness = self._derived_event_patch(event, assignment_rows, now=now)
        assignment_request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
                            action="assignment.update", entity_type="EventAssignments", entity_id=assignment_id,
                            operation="UPDATE", record=patch | ({"RespondedAt": merged["RespondedAt"]} if "RespondedAt" in merged and merged.get("RespondedAt") != existing.get("RespondedAt") else {}),
                            expected_version=expected_version)
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply_batch([assignment_request], now=now)[0]
            self.events.recalculate_conflicts(user, request_id=request_id, now=now, event_ids={UUID(str(existing["EventID"]))})
            return self._result(result.record, self.repository.get_row("Events", UUID(str(existing["EventID"]))), replayed=result.replayed)
        results = self.repository.apply_batch([
            assignment_request,
            self._event_recalculation_request(user, UUID(str(existing["EventID"])), event_patch, int(event["Version"]), request_id),
        ], now=now)
        result = results[0]
        self.events.recalculate_conflicts(user, request_id=request_id, now=now, event_ids={UUID(str(existing["EventID"]))})
        current_event = self.repository.get_row("Events", UUID(str(existing["EventID"])))
        return AssignmentMutationResult(assignment_id=assignment_id, version=result.version,
                                        assignment_status=AssignmentStatus(str(merged["AssignmentStatus"])),
                                        coverage_status=AssistantCoverageStatus(str(current_event.get("AssistantCoverageStatus", coverage.status.value))) if current_event else coverage.status,
                                        readiness_status=EventReadinessStatus(str(current_event.get("ReadinessStatus", readiness.status.value))) if current_event else readiness.status,
                                        readiness_reasons=current_event.get("ReadinessReasonJSON", [reason.model_dump() for reason in readiness.reasons]) if current_event else [reason.model_dump() for reason in readiness.reasons],
                                        replayed=result.replayed)

    def _ensure_unique(self, event_id: UUID, colleague_id: UUID) -> None:
        if any(str(row.get("EventID")) == str(event_id) and str(row.get("ColleagueID")) == str(colleague_id)
               and not row.get("DeletedAt") for row in self.repository.list_rows("EventAssignments")):
            raise AssignmentDuplicateError("colleague already has an active assignment for this event")

    def _event_assignments(self, event_id: UUID) -> list[dict[str, Any]]:
        return [row for row in self.repository.list_rows("EventAssignments")
                if str(row.get("EventID")) == str(event_id) and not row.get("DeletedAt")]

    def _derived_event_patch(self, event: dict[str, Any], assignments: list[dict[str, Any]], *, now: datetime | None) -> tuple[dict[str, Any], Any, Any]:
        state = self.events._state_from_row(event, assignments_override=assignments)
        coverage = derive_coverage(state)
        readiness = derive_readiness(state, now=now)
        return ({"AssistantCoverageStatus": coverage.status.value,
                 "ReadinessStatus": readiness.status.value,
                 "ReadinessReasonJSON": [reason.model_dump() for reason in readiness.reasons],
                 "LastOperationalCalculatedAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat()}, coverage, readiness)

    @staticmethod
    def _event_recalculation_request(user: ApplicationUser, event_id: UUID, patch: dict[str, Any], expected_version: int,
                                      root_request_id: UUID) -> MutationRequest:
        return MutationRequest(request_id=uuid5(NAMESPACE_URL, f"vadhiyar/assignment-event-recalc/{root_request_id}"),
                               user_id=user.user_id, user_email=user.email, action="assignment.recalculate_event",
                               entity_type="Events", entity_id=event_id, operation="UPDATE", record=patch,
                               expected_version=expected_version)

    def _result(self, assignment: dict[str, Any], event: dict[str, Any] | None, *, replayed: bool) -> AssignmentMutationResult:
        event = event or {}
        return AssignmentMutationResult(assignment_id=UUID(str(assignment["AssignmentID"])), version=int(assignment.get("Version", 1)),
                                        assignment_status=AssignmentStatus(str(assignment["AssignmentStatus"])),
                                        coverage_status=AssistantCoverageStatus(str(event.get("AssistantCoverageStatus", "NOT_REQUIRED"))),
                                        readiness_status=EventReadinessStatus(str(event.get("ReadinessStatus", "NOT_EVALUATED"))),
                                        readiness_reasons=event.get("ReadinessReasonJSON") or [], replayed=replayed)


class AssignmentServiceUnavailable(RuntimeError):
    pass


class UnavailableAssignmentService:
    def list(self, *args, **kwargs): raise AssignmentServiceUnavailable("authoritative assignment repository is not configured")
    def create(self, *args, **kwargs): raise AssignmentServiceUnavailable("authoritative assignment repository is not configured")
    def update(self, *args, **kwargs): raise AssignmentServiceUnavailable("authoritative assignment repository is not configured")
