from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.domain.entities import (
    AssignmentState, CeremonyState, ClientCreateInput, MaterialChangeResult, ReadinessResult, TaskState,
)
from app.domain.state import apply_material_change, derive_coverage, derive_readiness
from app.models.enums import AssignmentStatus, AssistantCoverageStatus


class DomainValidationError(ValueError):
    pass


class VersionConflictError(ValueError):
    pass


class ClientAggregate(BaseModel):
    client_id: UUID
    input: ClientCreateInput
    version: int = 1


class EventAggregate(BaseModel):
    event_id: UUID
    client_id: UUID
    title: str
    state: CeremonyState


class EventMutationResult(BaseModel):
    event: EventAggregate
    coverage_status: AssistantCoverageStatus
    readiness: ReadinessResult
    material_change: MaterialChangeResult | None = None


class CoreDomainService:
    """Small domain service used now by tests and later API/repository adapters.

    It is intentionally in-memory and non-production; authoritative persistence will
    be supplied by the Sheets repository without moving these domain rules into HTTP.
    """

    def __init__(self) -> None:
        self.clients: dict[UUID, ClientAggregate] = {}
        self.events: dict[UUID, EventAggregate] = {}

    def create_client(self, client: ClientCreateInput) -> ClientAggregate:
        aggregate = ClientAggregate(client_id=uuid4(), input=client)
        self.clients[aggregate.client_id] = aggregate
        return aggregate

    def create_event(self, client_id: UUID, title: str, state: CeremonyState) -> EventMutationResult:
        if client_id not in self.clients:
            raise DomainValidationError("client does not exist")
        if not title.strip():
            raise DomainValidationError("event title is required")
        aggregate = EventAggregate(event_id=uuid4(), client_id=client_id, title=title.strip(), state=state)
        self.events[aggregate.event_id] = aggregate
        return self._result(aggregate)

    def assign(self, event_id: UUID, colleague_id: UUID, assigned_role: str, status: AssignmentStatus = AssignmentStatus.PENDING) -> EventMutationResult:
        aggregate = self._event(event_id)
        if any(assignment.colleague_id == colleague_id for assignment in aggregate.state.assignments):
            raise DomainValidationError("colleague is already assigned to this event")
        aggregate.state.assignments.append(AssignmentState(assignment_id=uuid4(), colleague_id=colleague_id, status=status, assigned_role=assigned_role))
        aggregate.state.version += 1
        return self._result(aggregate)

    def update_event(self, event_id: UUID, expected_version: int, patch: dict[str, object]) -> EventMutationResult:
        aggregate = self._event(event_id)
        if aggregate.state.version != expected_version:
            raise VersionConflictError(f"expected version {expected_version}, current version {aggregate.state.version}")
        changed_fields = set(patch)
        material_change = apply_material_change(aggregate.state, changed_fields)
        state_data = aggregate.state.model_dump()
        state_data.update(patch)
        state_data["version"] = material_change.version
        state_data["client_confirmation_status"] = material_change.client_confirmation_status
        state_data["calendar_projection_required"] = material_change.calendar_projection_required
        aggregate.state = CeremonyState.model_validate(state_data)
        return self._result(aggregate, material_change)

    def add_task(self, event_id: UUID, task: TaskState) -> EventMutationResult:
        aggregate = self._event(event_id)
        aggregate.state.tasks.append(task)
        aggregate.state.version += 1
        return self._result(aggregate)

    def _event(self, event_id: UUID) -> EventAggregate:
        try:
            return self.events[event_id]
        except KeyError as error:
            raise DomainValidationError("event does not exist") from error

    def _result(self, aggregate: EventAggregate, material_change: MaterialChangeResult | None = None) -> EventMutationResult:
        return EventMutationResult(event=aggregate, coverage_status=derive_coverage(aggregate.state).status, readiness=derive_readiness(aggregate.state), material_change=material_change)
