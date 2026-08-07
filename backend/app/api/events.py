from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import AnyUrl, BaseModel, ConfigDict, Field

from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.models import AuthenticatedSession
from app.models.enums import ClientConfirmationStatus, EventLifecycleStatus
from app.repositories.transactional import IdempotencyConflict, RepositoryVersionConflict
from app.services.clients import ClientNotFoundError
from app.services.events import EventCreate, EventDetail, EventMutationResult, EventNotFoundError, EventService, EventServiceUnavailable, UnavailableEventService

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
    calendar_projection_required: bool = Field(default=False, alias="calendarProjectionRequired")

    def to_domain(self) -> EventCreate:
        data = self.model_dump()
        if data.get("maps_url") is not None:
            data["maps_url"] = str(data["maps_url"])
        return EventCreate.model_validate(data)


def get_event_service() -> EventService | UnavailableEventService:
    return UnavailableEventService()


@router.get("", response_model=list[dict[str, object]])
def list_events(
    session: AuthenticatedSession = Depends(current_session),
    service: EventService | UnavailableEventService = Depends(get_event_service),
) -> list[dict[str, object]]:
    try:
        return service.list(session.user)
    except EventServiceUnavailable as error:
        raise HTTPException(status_code=503, detail="EVENT_SERVICE_UNAVAILABLE") from error


@router.post("", response_model=EventMutationResult, status_code=status.HTTP_201_CREATED)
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
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (RepositoryVersionConflict, IdempotencyConflict) as error:
        raise HTTPException(status_code=409, detail="MUTATION_CONFLICT") from error


@router.get("/{event_id}", response_model=EventDetail)
def get_event(
    event_id: UUID,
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
