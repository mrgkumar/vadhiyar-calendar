from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import RecordState
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.event_types import (
    EventTypeCreate, EventTypeMutationResult, EventTypeNotFoundError, EventTypeService,
    EventTypeServiceUnavailable, UnavailableEventTypeService,
)
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/event-types", tags=["event-types"])


class EventTypeInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    name: str = Field(min_length=1)
    default_duration_minutes: int | None = Field(default=None, alias="defaultDurationMinutes", ge=1)
    default_preparation_note: str | None = Field(default=None, alias="defaultPreparationNote")
    default_requirements: str | None = Field(default=None, alias="defaultRequirements")
    record_state: RecordState = Field(alias="recordState")
    sort_order: int = Field(default=0, alias="sortOrder")

    def to_domain(self) -> EventTypeCreate:
        return EventTypeCreate.model_validate(self.model_dump())


class EventTypePatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    name: str | None = Field(default=None, min_length=1)
    default_duration_minutes: int | None = Field(default=None, alias="defaultDurationMinutes", ge=1)
    default_preparation_note: str | None = Field(default=None, alias="defaultPreparationNote")
    default_requirements: str | None = Field(default=None, alias="defaultRequirements")
    record_state: RecordState | None = Field(default=None, alias="recordState")
    sort_order: int | None = Field(default=None, alias="sortOrder")

    def to_patch(self) -> dict[str, object]:
        names = {"name": "Name", "default_duration_minutes": "DefaultDurationMinutes", "default_preparation_note": "DefaultPreparationNote",
                 "default_requirements": "DefaultRequirements", "record_state": "RecordState", "sort_order": "SortOrder"}
        return {names[key]: (value.value if isinstance(value, RecordState) else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


def get_event_type_service() -> EventTypeService | UnavailableEventTypeService:
    repo = get_runtime_repository()
    return EventTypeService(repo) if repo else UnavailableEventTypeService()


@router.get("", operation_id="listEventTypes", response_model=list[dict[str, object]])
def list_event_types(
    _session: AuthenticatedSession = Depends(current_session),
    service: EventTypeService | UnavailableEventTypeService = Depends(get_event_type_service),
) -> list[dict[str, object]]:
    try:
        return service.list()
    except EventTypeServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_TYPE_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createEventType", response_model=EventTypeMutationResult, status_code=status.HTTP_201_CREATED)
def create_event_type(
    payload: EventTypeInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: EventTypeService | UnavailableEventTypeService = Depends(get_event_type_service),
) -> EventTypeMutationResult:
    try:
        return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except EventTypeServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_TYPE_SERVICE_UNAVAILABLE") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.patch("/{event_type_id}", operation_id="updateEventType", response_model=EventTypeMutationResult)
def update_event_type(
    event_type_id: Annotated[UUID, Path(alias="eventTypeId")],
    payload: EventTypePatch,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: EventTypeService | UnavailableEventTypeService = Depends(get_event_type_service),
) -> EventTypeMutationResult:
    try:
        return service.update(session.user, event_type_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except EventTypeServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_TYPE_SERVICE_UNAVAILABLE") from error
    except EventTypeNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
