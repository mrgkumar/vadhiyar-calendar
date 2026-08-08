from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Path, status
from pydantic import AnyUrl, BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import ClientConfirmationStatus, EventLifecycleStatus
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.clients import ClientNotFoundError
from app.services.events import (
    EventCreate, EventDetail, EventMutationResult,
    EventNotFoundError, EventService, EventServiceUnavailable, UnavailableEventService,
)
from app.services.conflicts import ConflictService
from app.runtime import get_runtime_repository

router = APIRouter(prefix="/events", tags=["events"])


class EventInput(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    client_id: UUID = Field(alias="clientId")
    event_type_id: UUID | None = Field(default=None, alias="eventTypeId")
    title: str = Field(min_length=1)
    start_datetime_utc: datetime = Field(alias="startDateTimeUtc")
    end_datetime_utc: datetime | None = Field(default=None, alias="endDateTimeUtc")
    timezone: str
    location: str | None = None
    location_pending: bool = Field(default=False, alias="locationPending")
    maps_url: AnyUrl | None = Field(default=None, alias="mapsUrl")
    lifecycle_status: EventLifecycleStatus = Field(alias="lifecycleStatus")
    client_confirmation_status: ClientConfirmationStatus = Field(default=ClientConfirmationStatus.UNKNOWN, alias="clientConfirmationStatus")
    requirements: str | None = None
    assistant_visible_notes: str | None = Field(default=None, alias="assistantVisibleNotes")
    internal_notes: str | None = Field(default=None, alias="internalNotes")
    coverage_required: bool = Field(alias="coverageRequired")
    calendar_projection_required: bool = Field(alias="calendarProjectionRequired")

    def to_domain(self) -> EventCreate:
        data = self.model_dump()
        if data.get("maps_url") is not None:
            data["maps_url"] = str(data["maps_url"])
        return EventCreate.model_validate(data)


class EventPatch(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    event_type_id: UUID | None = Field(default=None, alias="eventTypeId")
    title: str | None = Field(default=None, min_length=1)
    start_datetime_utc: datetime | None = Field(default=None, alias="startDateTimeUtc")
    end_datetime_utc: datetime | None = Field(default=None, alias="endDateTimeUtc")
    timezone: str | None = Field(default=None, min_length=1)
    location: str | None = None
    location_pending: bool | None = Field(default=None, alias="locationPending")
    maps_url: AnyUrl | None = Field(default=None, alias="mapsUrl")
    lifecycle_status: EventLifecycleStatus | None = Field(default=None, alias="lifecycleStatus")
    client_confirmation_status: ClientConfirmationStatus | None = Field(default=None, alias="clientConfirmationStatus")
    requirements: str | None = None
    assistant_visible_notes: str | None = Field(default=None, alias="assistantVisibleNotes")
    internal_notes: str | None = Field(default=None, alias="internalNotes")
    coverage_required: bool | None = Field(default=None, alias="coverageRequired")
    calendar_projection_required: bool | None = Field(default=None, alias="calendarProjectionRequired")

    def to_patch(self) -> dict[str, object]:
        names = {"event_type_id": "EventTypeID", "title": "Title", "start_datetime_utc": "StartDateTimeUTC", "end_datetime_utc": "EndDateTimeUTC", "timezone": "Timezone",
                 "location": "Location", "location_pending": "LocationPending", "maps_url": "MapsURL",
                 "lifecycle_status": "LifecycleStatus", "client_confirmation_status": "ClientConfirmationStatus",
                 "requirements": "Requirements", "assistant_visible_notes": "AssistantVisibleNotes",
                 "internal_notes": "InternalNotes", "coverage_required": "CoverageRequired",
                 "calendar_projection_required": "CalendarProjectionRequired"}
        return {names[key]: (str(value) if isinstance(value, (AnyUrl, UUID)) else value.value if hasattr(value, "value") else value)
                for key, value in self.model_dump(exclude_unset=True).items()}


def get_event_service() -> EventService | UnavailableEventService:
    repo = get_runtime_repository()
    return EventService(repo, conflict_service=ConflictService(repo)) if repo else UnavailableEventService()


@router.get("", operation_id="listEvents", response_model=list[dict[str, object]])
def list_events(
    session: AuthenticatedSession = Depends(current_session),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user)
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error


@router.post("", operation_id="createEvent", response_model=EventMutationResult, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventInput,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> EventMutationResult:
    try:
        return service.create(session.user, payload.to_domain(), request_id=idempotency_key)
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error
    except ClientNotFoundError as error:
        raise HTTPException(status_code=404, detail="CLIENT_NOT_FOUND") from error
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="EVENT_TYPE_NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.get("/{event_id}", operation_id="getEvent", response_model=EventDetail)
def get_event(
    event_id: Annotated[UUID, Path(alias="eventId")],
    session: AuthenticatedSession = Depends(current_session),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> EventDetail:
    try:
        result = service.get(session.user, event_id)
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error
    if result is None:
        raise HTTPException(status_code=404, detail="NOT_FOUND")
    return result


@router.patch("/{event_id}", operation_id="updateEvent", response_model=EventMutationResult)
def update_event(
    event_id: Annotated[UUID, Path(alias="eventId")],
    payload: EventPatch,
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> EventMutationResult:
    try:
        return service.update(session.user, event_id, payload.to_patch(), expected_version=expected_version, request_id=idempotency_key)
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error


@router.delete("/{event_id}", operation_id="archiveEvent", status_code=status.HTTP_204_NO_CONTENT)
def archive_event(
    event_id: Annotated[UUID, Path(alias="eventId")],
    idempotency_key: UUID = Header(alias="Idempotency-Key"),
    expected_version: int = Header(alias="If-Match-Version", ge=1),
    session: AuthenticatedSession = Depends(require_admin_session),
    _csrf_token: str = Depends(require_csrf),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> None:
    try:
        service.archive(session.user, event_id, expected_version=expected_version, request_id=idempotency_key)
        return None
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error
    except EventNotFoundError as error:
        raise HTTPException(status_code=404, detail="NOT_FOUND") from error
    except PermissionError as error:
        raise HTTPException(status_code=403, detail="FORBIDDEN") from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="VERSION_CONFLICT" if isinstance(error, RepositoryVersionConflict) else "MUTATION_CONFLICT") from error
