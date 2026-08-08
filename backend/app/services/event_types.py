from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.models.enums import RecordState
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository


class EventTypeCreate(BaseModel):
    name: str = Field(min_length=1)
    default_duration_minutes: int | None = Field(default=None, ge=1)
    default_preparation_note: str | None = None
    default_requirements: str | None = None
    record_state: RecordState
    sort_order: int = 0


class EventTypeMutationResult(BaseModel):
    event_type_id: UUID
    version: int
    replayed: bool = False


class EventTypeRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...

    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...


class EventTypeNotFoundError(KeyError):
    pass


class EventTypeService:
    def __init__(self, repository: EventTypeRepository) -> None:
        self.repository = repository

    def list(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.repository.list_rows("EventTypes") if not row.get("DeletedAt")]

    def create(self, user: ApplicationUser, data: EventTypeCreate, *, request_id: UUID,
               now: datetime | None = None) -> EventTypeMutationResult:
        self._require_admin(user)
        event_type_id = uuid5(NAMESPACE_URL, f"vadhiyar/event-type/{request_id}")
        existing = self.repository.get_row("EventTypes", event_type_id)
        timestamp = (existing or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="event-type.create", entity_type="EventTypes", entity_id=event_type_id,
            operation="CREATE", record={
                "EventTypeID": str(event_type_id), "Name": data.name,
                "DefaultDurationMinutes": data.default_duration_minutes,
                "DefaultPreparationNote": data.default_preparation_note,
                "DefaultRequirements": data.default_requirements, "RecordState": data.record_state.value,
                "SortOrder": data.sort_order, "Version": 1, "CreatedAt": timestamp,
                "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
            },
        ), now=now)
        return EventTypeMutationResult(event_type_id=event_type_id, version=result.version, replayed=result.replayed)

    def update(self, user: ApplicationUser, event_type_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> EventTypeMutationResult:
        self._require_admin(user)
        existing = self.repository.get_row("EventTypes", event_type_id)
        if existing is None or existing.get("DeletedAt"):
            raise EventTypeNotFoundError(event_type_id)
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="event-type.update", entity_type="EventTypes", entity_id=event_type_id,
            operation="UPDATE", record=patch, expected_version=expected_version,
        ), now=now)
        return EventTypeMutationResult(event_type_id=event_type_id, version=result.version, replayed=result.replayed)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate event types")


class EventTypeServiceUnavailable(RuntimeError):
    pass


class UnavailableEventTypeService:
    def list(self, *args, **kwargs): raise EventTypeServiceUnavailable("authoritative event-type repository is not configured")
    def create(self, *args, **kwargs): raise EventTypeServiceUnavailable("authoritative event-type repository is not configured")
    def update(self, *args, **kwargs): raise EventTypeServiceUnavailable("authoritative event-type repository is not configured")
