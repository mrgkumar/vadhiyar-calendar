from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field, model_validator

from app.auth.models import ApplicationUser
from app.authorization.policy import project_event
from app.domain.entities import CeremonyState
from app.domain.state import derive_coverage, derive_readiness
from app.models.enums import (
    AssistantCoverageStatus, CalendarSyncStatus, ClientConfirmationStatus,
    EventLifecycleStatus, EventReadinessStatus,
)
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientNotFoundError


class EventCreate(BaseModel):
    client_id: UUID
    event_type_id: UUID | None = None
    title: str = Field(min_length=1)
    start_datetime_utc: datetime
    end_datetime_utc: datetime | None = None
    timezone: str
    location: str | None = None
    location_pending: bool = False
    maps_url: str | None = None
    lifecycle_status: EventLifecycleStatus
    client_confirmation_status: ClientConfirmationStatus = ClientConfirmationStatus.UNKNOWN
    requirements: str | None = None
    assistant_visible_notes: str | None = None
    internal_notes: str | None = None
    calendar_projection_required: bool = False

    @model_validator(mode="after")
    def validate_interval(self) -> "EventCreate":
        if self.end_datetime_utc is not None and self.end_datetime_utc <= self.start_datetime_utc:
            raise ValueError("event end must be after event start")
        if not self.location and not self.location_pending and self.lifecycle_status is EventLifecycleStatus.CONFIRMED:
            # The event may be created incomplete, but the state engine must explain it.
            return self
        return self


class EventMutationResult(BaseModel):
    event_id: UUID
    version: int
    coverage_status: AssistantCoverageStatus
    readiness_status: EventReadinessStatus
    readiness_reasons: list[dict[str, str]]
    replayed: bool = False


class EventDetail(BaseModel):
    event: dict[str, Any]
    assignments: list[dict[str, Any]]
    tasks: list[dict[str, Any]]
    conflicts: list[dict[str, Any]]


class EventRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...

    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...


class EventNotFoundError(KeyError):
    pass


class EventService:
    def __init__(self, repository: EventRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        allowed = self._allowed_event_ids(user)
        result = []
        for row in self.repository.list_rows("Events"):
            if row.get("DeletedAt") or (allowed is not None and str(row.get("EventID")) not in allowed):
                continue
            projected = project_event(user, row, assigned_colleague_ids=self._assigned_colleagues(row.get("EventID")))
            if projected is not None:
                result.append(projected)
        return result

    def get(self, user: ApplicationUser, event_id: UUID) -> EventDetail | None:
        row = self.repository.get_row("Events", event_id)
        if row is None or row.get("DeletedAt"):
            return None
        if self._allowed_event_ids(user) is not None and str(event_id) not in self._allowed_event_ids(user):
            return None
        event = project_event(user, row, assigned_colleague_ids=self._assigned_colleagues(event_id))
        if event is None:
            return None
        return EventDetail(
            event=event,
            assignments=[dict(item) for item in self.repository.list_rows("EventAssignments") if str(item.get("EventID")) == str(event_id) and not item.get("DeletedAt")],
            tasks=[dict(item) for item in self.repository.list_rows("Tasks") if str(item.get("RelatedEntityID")) == str(event_id) and not item.get("DeletedAt")],
            conflicts=[dict(item) for item in self.repository.list_rows("DetectedConflicts") if str(item.get("EventID")) == str(event_id) and not item.get("DeletedAt")],
        )

    def create(self, user: ApplicationUser, data: EventCreate, *, request_id: UUID,
               now: datetime | None = None) -> EventMutationResult:
        client = self.repository.get_row("Clients", data.client_id)
        if client is None or client.get("DeletedAt"):
            raise ClientNotFoundError(data.client_id)
        if data.event_type_id is not None:
            event_type = self.repository.get_row("EventTypes", data.event_type_id)
            if event_type is None or event_type.get("DeletedAt"):
                raise EventNotFoundError(data.event_type_id)
        event_id = uuid5(NAMESPACE_URL, f"vadhiyar/event/{request_id}")
        timestamp = (self.repository.get_row("Events", event_id) or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        state = CeremonyState(lifecycle_status=data.lifecycle_status, client_confirmation_status=data.client_confirmation_status,
                              start_datetime_utc=data.start_datetime_utc, end_datetime_utc=data.end_datetime_utc,
                              location=data.location, location_pending=data.location_pending)
        coverage = derive_coverage(state)
        readiness = derive_readiness(state, now=now)
        record = {
            "EventID": str(event_id), "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL",
            "OccurrenceOverride": False, "GeneratedFromSeriesVersion": None, "ClientID": str(data.client_id),
            "EventTypeID": str(data.event_type_id) if data.event_type_id else None, "Title": data.title,
            "StartDateTimeUTC": data.start_datetime_utc.isoformat(), "EndDateTimeUTC": data.end_datetime_utc.isoformat() if data.end_datetime_utc else None,
            "Timezone": data.timezone, "Location": data.location, "LocationPending": data.location_pending,
            "MapsURL": data.maps_url, "LifecycleStatus": data.lifecycle_status.value,
            "ClientConfirmationStatus": data.client_confirmation_status.value, "AssistantCoverageStatus": coverage.status.value,
            "ReadinessStatus": readiness.status.value, "ReadinessReasonJSON": [reason.model_dump() for reason in readiness.reasons],
            "LastOperationalCalculatedAt": timestamp, "Requirements": data.requirements,
            "AssistantVisibleNotes": data.assistant_visible_notes, "InternalNotes": data.internal_notes,
            "CalendarProjectionRequired": data.calendar_projection_required, "CalendarEventID": None,
            "CalendarSyncStatus": CalendarSyncStatus.NOT_REQUIRED.value, "Version": 1, "CreatedAt": timestamp,
            "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
        }
        result = self.repository.apply(MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email, action="event.create",
            entity_type="Events", entity_id=event_id, operation="CREATE", record=record,
        ), now=now)
        return EventMutationResult(event_id=event_id, version=result.version, coverage_status=coverage.status,
                                   readiness_status=readiness.status, readiness_reasons=[reason.model_dump() for reason in readiness.reasons],
                                   replayed=result.replayed)

    def _allowed_event_ids(self, user: ApplicationUser) -> set[str] | None:
        from app.models.enums import Role
        if user.role is Role.ADMIN:
            return None
        return {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}

    def _assigned_colleagues(self, event_id: UUID | str | None) -> set[str]:
        return {str(row.get("ColleagueID")) for row in self.repository.list_rows("EventAssignments")
                if str(row.get("EventID")) == str(event_id) and not row.get("DeletedAt")}


class EventServiceUnavailable(RuntimeError):
    pass


class UnavailableEventService:
    def list(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def get(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def create(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
