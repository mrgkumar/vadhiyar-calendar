from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field, model_validator

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin, project_assignment, project_conflict, project_event, project_task
from app.domain.entities import AssignmentState, CeremonyState, OperationalRisk, TaskState
from app.domain.ritual_profile import validate_client_ritual_profile
from app.domain.state import apply_material_change, derive_coverage, derive_readiness
from app.models.enums import (
    AssistantCoverageStatus, AssignmentStatus, CalendarSyncStatus, ClientConfirmationStatus,
    EventLifecycleStatus, EventReadinessStatus, OperationalConflictSeverity, OperationalConflictStatus,
    OperationalConflictType, TaskRelatedEntityType, TaskStatus,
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
    coverage_required: bool = False
    calendar_projection_required: bool = False

    @model_validator(mode="after")
    def validate_interval(self) -> "EventCreate":
        if self.end_datetime_utc is not None and self.end_datetime_utc <= self.start_datetime_utc:
            raise ValueError("event end must be after event start")
        if self.lifecycle_status is EventLifecycleStatus.CONFIRMED:
            if self.end_datetime_utc is None:
                raise ValueError("confirmed event requires a valid end time")
            if not self.location and not self.location_pending:
                raise ValueError("confirmed event requires a location or explicit locationPending=true")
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


class ConflictRecalculationService(Protocol):
    def recalculate(self, user: ApplicationUser, *, request_id: UUID, now: datetime | None = None,
                    event_ids: set[UUID] | None = None) -> dict[str, int]: ...


class EventNotFoundError(KeyError):
    pass


class EventMutationResultWithArchive(EventMutationResult):
    archived: bool = False


class EventService:
    def __init__(self, repository: EventRepository, conflict_service: ConflictRecalculationService | None = None) -> None:
        self.repository = repository
        if conflict_service is None:
            # Keep every authoritative EventService composition covered by the
            # same recalculation seam, including migration and worker paths.
            from app.services.conflicts import ConflictService
            conflict_service = ConflictService(repository)  # type: ignore[arg-type]
        self.conflict_service = conflict_service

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
        assignments = [project_assignment(user, item) for item in self.repository.list_rows("EventAssignments")
                       if str(item.get("EventID")) == str(event_id) and not item.get("DeletedAt")]
        assignments = [item for item in assignments if item is not None]
        authorized_event_ids = {str(event_id)}
        return EventDetail(
            event=event,
            assignments=assignments,
            tasks=[project_task(user, item, authorized_event_ids=authorized_event_ids) for item in self.repository.list_rows("Tasks")
                   if str(item.get("RelatedEntityID")) == str(event_id)
                   and item.get("RelatedEntityType") == TaskRelatedEntityType.EVENT.value
                   and not item.get("DeletedAt")],
            conflicts=[project_conflict(user, item, authorized_event_ids=authorized_event_ids) for item in self.repository.list_rows("DetectedConflicts")
                       if (str(item.get("EventID")) == str(event_id)
                           or str(item.get("RelatedEventID")) == str(event_id))
                       and not item.get("DeletedAt")],
        )

    def create(self, user: ApplicationUser, data: EventCreate, *, request_id: UUID,
               now: datetime | None = None) -> EventMutationResult:
        if not is_admin(user):
            raise PermissionError("only administrators may create events")
        client = self.repository.get_row("Clients", data.client_id)
        if client is None or client.get("DeletedAt"):
            raise ClientNotFoundError(data.client_id)
        if data.event_type_id is not None:
            event_type = self.repository.get_row("EventTypes", data.event_type_id)
            if event_type is None or event_type.get("DeletedAt"):
                raise EventNotFoundError(data.event_type_id)
            validate_client_ritual_profile(client, event_type)
        event_id = uuid5(NAMESPACE_URL, f"vadhiyar/event/{request_id}")
        timestamp = (self.repository.get_row("Events", event_id) or {}).get("CreatedAt") or (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        state = CeremonyState(lifecycle_status=data.lifecycle_status, client_confirmation_status=data.client_confirmation_status,
                              start_datetime_utc=data.start_datetime_utc, end_datetime_utc=data.end_datetime_utc,
                              location=data.location, location_pending=data.location_pending,
                              coverage_required=data.coverage_required)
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
            "CoverageRequired": data.coverage_required, "ReadinessStatus": readiness.status.value, "ReadinessReasonJSON": [reason.model_dump() for reason in readiness.reasons],
            "LastOperationalCalculatedAt": timestamp, "Requirements": data.requirements,
            "AssistantVisibleNotes": data.assistant_visible_notes, "InternalNotes": data.internal_notes,
            "CalendarProjectionRequired": data.calendar_projection_required, "CalendarEventID": None,
            "CalendarSyncStatus": CalendarSyncStatus.PENDING.value if data.calendar_projection_required and data.lifecycle_status is EventLifecycleStatus.CONFIRMED else CalendarSyncStatus.NOT_REQUIRED.value, "Version": 1, "CreatedAt": timestamp,
            "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
        }
        event_request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email, action="event.create",
            entity_type="Events", entity_id=event_id, operation="CREATE", record=record,
        )
        if getattr(self.repository, "get_processed", lambda _request_id: None)(request_id) is not None:
            result = self.repository.apply(event_request, now=now)
            if data.lifecycle_status is EventLifecycleStatus.CONFIRMED:
                self.recalculate_conflicts(user, request_id=request_id, now=now)
            return self._result_from_authoritative_row(event_id, result, replayed=result.replayed)
        requests = [event_request]
        queue_request = self._calendar_queue_request(user, event_id, record, request_id=request_id, now=now)
        if queue_request is not None:
            requests.append(queue_request)
        results = self._apply_requests(requests, now=now)
        result = results[0]
        if data.lifecycle_status is EventLifecycleStatus.CONFIRMED:
            self.recalculate_conflicts(user, request_id=request_id, now=now)
        return self._result_from_authoritative_row(event_id, result, replayed=result.replayed,
                                                   fallback=EventMutationResult(event_id=event_id, version=result.version,
                                                       coverage_status=coverage.status, readiness_status=readiness.status,
                                                       readiness_reasons=[reason.model_dump() for reason in readiness.reasons],
                                                       replayed=result.replayed))

    def update(self, user: ApplicationUser, event_id: UUID, patch: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> EventMutationResult:
        if not is_admin(user):
            raise PermissionError("only administrators may update events")
        existing = self.repository.get_row("Events", event_id)
        if existing is None or existing.get("DeletedAt"):
            raise EventNotFoundError(event_id)
        if "EventTypeID" in patch and patch["EventTypeID"] is not None:
            event_type = self.repository.get_row("EventTypes", UUID(str(patch["EventTypeID"])))
            if event_type is None or event_type.get("DeletedAt") or event_type.get("RecordState") == "ARCHIVED":
                raise EventNotFoundError(patch["EventTypeID"])
        merged = dict(existing)
        merged.update(patch)
        if merged.get("EndDateTimeUTC") and _as_datetime(merged["EndDateTimeUTC"]) <= _as_datetime(merged["StartDateTimeUTC"]):
            raise ValueError("event end must be after event start")
        if merged.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value:
            if not merged.get("EndDateTimeUTC"):
                raise ValueError("confirmed event requires a valid end time")
            if not merged.get("Location") and not _as_bool(merged.get("LocationPending")):
                raise ValueError("confirmed event requires a location or explicit locationPending=true")
        state = self._state_from_row(merged)
        changed = {self._state_field(key) for key in patch}
        material = apply_material_change(state, changed)
        readiness = derive_readiness(state, now=now)
        coverage = derive_coverage(state)
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        server_patch = dict(patch)
        server_patch.update({
            "ClientConfirmationStatus": material.client_confirmation_status.value,
            "CalendarProjectionRequired": material.calendar_projection_required,
            "AssistantCoverageStatus": coverage.status.value,
            "ReadinessStatus": readiness.status.value,
            "ReadinessReasonJSON": [reason.model_dump() for reason in readiness.reasons],
            "LastOperationalCalculatedAt": timestamp,
        })
        if material.calendar_projection_required and merged.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value:
            server_patch["CalendarSyncStatus"] = CalendarSyncStatus.PENDING.value
        event_request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="event.update", entity_type="Events", entity_id=event_id,
            operation="UPDATE", record=server_patch, expected_version=expected_version,
        )
        if getattr(self.repository, "get_processed", lambda _request_id: None)(request_id) is not None:
            result = self.repository.apply(event_request, now=now)
            if material.follow_up_suggested or (
                merged.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value
                and existing.get("LifecycleStatus") != EventLifecycleStatus.CONFIRMED.value
            ):
                self.recalculate_conflicts(user, request_id=request_id, now=now)
            return self._result_from_authoritative_row(event_id, result, replayed=result.replayed)
        requests = [event_request]
        merged_after = dict(merged)
        merged_after.update(server_patch)
        queue_request = self._calendar_queue_request(user, event_id, merged_after, request_id=request_id, now=now)
        if queue_request is not None:
            requests.append(queue_request)
        results = self._apply_requests(requests, now=now)
        result = results[0]
        if material.follow_up_suggested or (
            merged.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value
            and existing.get("LifecycleStatus") != EventLifecycleStatus.CONFIRMED.value
        ):
            self.recalculate_conflicts(user, request_id=request_id, now=now)
        return self._result_from_authoritative_row(event_id, result, replayed=result.replayed,
                                                   fallback=EventMutationResult(event_id=event_id, version=result.version,
                                                       coverage_status=coverage.status, readiness_status=readiness.status,
                                                       readiness_reasons=[reason.model_dump() for reason in readiness.reasons],
                                                       replayed=result.replayed))

    def archive(self, user: ApplicationUser, event_id: UUID, *, expected_version: int,
                request_id: UUID, now: datetime | None = None) -> EventMutationResultWithArchive:
        if not is_admin(user):
            raise PermissionError("only administrators may archive events")
        existing = self.repository.get_row("Events", event_id)
        if existing is None or existing.get("DeletedAt"):
            raise EventNotFoundError(event_id)
        event_request = MutationRequest(
            request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="event.archive", entity_type="Events", entity_id=event_id,
            operation="DELETE", record={}, expected_version=expected_version,
        )
        if getattr(self.repository, "get_processed", lambda _request_id: None)(request_id) is not None:
            result = self.repository.apply(event_request, now=now)
            return EventMutationResultWithArchive(event_id=event_id, version=result.version,
                                                  coverage_status=AssistantCoverageStatus(existing.get("AssistantCoverageStatus", "NOT_REQUIRED")),
                                                  readiness_status=EventReadinessStatus(existing.get("ReadinessStatus", "NOT_EVALUATED")),
                                                  readiness_reasons=existing.get("ReadinessReasonJSON") or [], replayed=result.replayed, archived=True)
        requests = [event_request]
        queue_request = self._calendar_queue_request(user, event_id, existing, request_id=request_id, now=now, force_delete=True)
        if queue_request is not None:
            requests.append(queue_request)
        results = self._apply_requests(requests, now=now)
        result = results[0]
        return EventMutationResultWithArchive(event_id=event_id, version=result.version,
                                              coverage_status=AssistantCoverageStatus(existing.get("AssistantCoverageStatus", "NOT_REQUIRED")),
                                              readiness_status=EventReadinessStatus(existing.get("ReadinessStatus", "NOT_EVALUATED")),
                                              readiness_reasons=existing.get("ReadinessReasonJSON") or [], replayed=result.replayed, archived=True)

    @staticmethod
    def _state_field(sheet_field: str) -> str:
        return {
            "StartDateTimeUTC": "start_datetime_utc", "EndDateTimeUTC": "end_datetime_utc", "Timezone": "timezone",
            "Location": "location", "EventTypeID": "event_type_id", "CoverageRequired": "coverage_required",
        }.get(sheet_field, sheet_field)

    def _state_from_row(self, row: dict[str, Any], assignments_override: list[dict[str, Any]] | None = None,
                        tasks_override: list[dict[str, Any]] | None = None,
                        operational_risks_override: list[dict[str, Any]] | None = None) -> CeremonyState:
        assignments: list[AssignmentState] = []
        assignment_rows = assignments_override if assignments_override is not None else self.repository.list_rows("EventAssignments")
        for item in assignment_rows:
            if str(item.get("EventID")) != str(row.get("EventID")) or item.get("DeletedAt"):
                continue
            assignments.append(AssignmentState(assignment_id=UUID(str(item["AssignmentID"])), colleague_id=UUID(str(item["ColleagueID"])),
                                              status=AssignmentStatus(str(item["AssignmentStatus"])), assigned_role=str(item.get("AssignedRole") or "")))
        tasks: list[TaskState] = []
        for item in tasks_override if tasks_override is not None else self.repository.list_rows("Tasks"):
            if str(item.get("RelatedEntityID")) != str(row.get("EventID")) or item.get("DeletedAt"):
                continue
            tasks.append(TaskState(task_id=UUID(str(item["TaskID"])), related_entity_type=TaskRelatedEntityType(str(item["RelatedEntityType"])),
                                   related_entity_id=UUID(str(item["RelatedEntityID"])), title=str(item["Title"]),
                                   due_at_utc=datetime.fromisoformat(item["DueAtUTC"]) if item.get("DueAtUTC") else None,
                                   task_status=TaskStatus(str(item["TaskStatus"])), is_blocking=_as_bool(item.get("IsBlocking"))))
        risks: list[OperationalRisk] = []
        for item in operational_risks_override if operational_risks_override is not None else self.repository.list_rows("DetectedConflicts"):
            if (str(item.get("EventID")) != str(row.get("EventID"))
                    and str(item.get("RelatedEventID")) != str(row.get("EventID"))) or item.get("DeletedAt"):
                continue
            risks.append(OperationalRisk(conflict_id=UUID(str(item["ConflictID"])), conflict_type=OperationalConflictType(str(item["ConflictType"])),
                                         severity=OperationalConflictSeverity(str(item["Severity"])), reason_code=str(item["ReasonCode"]),
                                         reason_text=str(item["ReasonText"]), suggested_action=str(item["SuggestedAction"]),
                                         status=OperationalConflictStatus(str(item["ConflictStatus"]))))
        return CeremonyState(lifecycle_status=EventLifecycleStatus(str(row["LifecycleStatus"])),
                             client_confirmation_status=ClientConfirmationStatus(str(row["ClientConfirmationStatus"])),
                             start_datetime_utc=_as_datetime(row["StartDateTimeUTC"]), end_datetime_utc=_as_datetime(row["EndDateTimeUTC"]) if row.get("EndDateTimeUTC") else None,
                             location=row.get("Location"), location_pending=_as_bool(row.get("LocationPending")),
                             coverage_required=_as_bool(row.get("CoverageRequired")), assignments=assignments, tasks=tasks, operational_risks=risks,
                             calendar_projection_required=_as_bool(row.get("CalendarProjectionRequired")), version=int(row.get("Version", 1)))

    @staticmethod
    def _result_from_record(record: dict[str, Any], version: int, *, replayed: bool) -> EventMutationResult:
        return EventMutationResult(event_id=UUID(str(record["EventID"])), version=version,
                                   coverage_status=AssistantCoverageStatus(str(record["AssistantCoverageStatus"])),
                                   readiness_status=EventReadinessStatus(str(record["ReadinessStatus"])),
                                   readiness_reasons=record.get("ReadinessReasonJSON") or [], replayed=replayed)

    def _result_from_authoritative_row(self, event_id: UUID, result: Any, *, replayed: bool,
                                       fallback: EventMutationResult | None = None) -> EventMutationResult:
        row = self.repository.get_row("Events", event_id)
        if row is None or row.get("DeletedAt"):
            return fallback or self._result_from_record(result.record, result.version, replayed=replayed)
        return self._result_from_record(row, int(row.get("Version", result.version)), replayed=replayed)

    def _allowed_event_ids(self, user: ApplicationUser) -> set[str] | None:
        from app.models.enums import Role
        if user.role is Role.ADMIN:
            return None
        return {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}

    def _assigned_colleagues(self, event_id: UUID | str | None) -> set[str]:
        return {str(row.get("ColleagueID")) for row in self.repository.list_rows("EventAssignments")
                if str(row.get("EventID")) == str(event_id) and not row.get("DeletedAt")}

    def _calendar_queue_request(self, user: ApplicationUser, event_id: UUID, event: dict[str, Any], *, request_id: UUID,
                                now: datetime | None, force_delete: bool = False) -> MutationRequest | None:
        if force_delete and not event.get("CalendarEventID"):
            return None
        if not force_delete and event.get("LifecycleStatus") == EventLifecycleStatus.CONFIRMED.value and event.get("CalendarProjectionRequired"):
            operation = "UPDATE" if event.get("CalendarEventID") else "CREATE"
        elif event.get("CalendarEventID"):
            operation = "DELETE"
        else:
            return None
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        # Queue identity is one durable row per event. Reuse it after SYNCED or
        # FAILED rather than issuing a duplicate CREATE for the deterministic ID.
        existing = next((row for row in self.repository.list_rows("CalendarSyncQueue") if str(row.get("EventID")) == str(event_id)
                         and not row.get("DeletedAt")), None)
        if existing:
            return MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/calendar"), user_id=user.user_id, user_email=user.email,
                action="calendar.enqueue", entity_type="CalendarSyncQueue", entity_id=UUID(str(existing["QueueID"])), operation="UPDATE",
                record={"Operation": operation, "Status": "PENDING", "AttemptCount": 0, "NextAttemptAt": timestamp, "LastAttemptAt": None, "LastErrorCode": None, "LastErrorMessage": None}, expected_version=int(existing["Version"]))
        queue_id = uuid5(NAMESPACE_URL, f"vadhiyar/calendar-queue/{event_id}")
        return MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/calendar"), user_id=user.user_id, user_email=user.email,
            action="calendar.enqueue", entity_type="CalendarSyncQueue", entity_id=queue_id, operation="CREATE", record={
                "QueueID": str(queue_id), "EventID": str(event_id), "Operation": operation, "Status": "PENDING", "AttemptCount": 0,
                "NextAttemptAt": timestamp, "LastAttemptAt": None, "LastErrorCode": None, "LastErrorMessage": None, "Version": 1,
                "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
            })

    def _apply_requests(self, requests: list[MutationRequest], *, now: datetime | None):
        apply_batch = getattr(self.repository, "apply_batch", None)
        return apply_batch(requests, now=now) if apply_batch else [self.repository.apply(requests[0], now=now)]

    def recalculate_conflicts(self, user: ApplicationUser, *, request_id: UUID, now: datetime | None,
                              event_ids: set[UUID] | None = None) -> None:
        if self.conflict_service is None:
            return
        recalculate = getattr(self.conflict_service, "recalculate_internal", self.conflict_service.recalculate)
        kwargs: dict[str, Any] = {"request_id": uuid5(NAMESPACE_URL, f"{request_id}/conflicts"), "now": now}
        if event_ids is not None:
            kwargs["event_ids"] = event_ids
        try:
            recalculate(user, **kwargs)
        except TypeError as error:
            # Keep small injected test/worker seams compatible while the
            # canonical ConflictService supports scoped recalculation.
            if event_ids is None or "event_ids" not in str(error):
                raise
            kwargs.pop("event_ids")
            recalculate(user, **kwargs)


class EventServiceUnavailable(RuntimeError):
    pass


class UnavailableEventService:
    def list(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def get(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def create(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def update(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")
    def archive(self, *args, **kwargs): raise EventServiceUnavailable("authoritative event repository is not configured")


def _as_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


def _as_bool(value: Any) -> bool:
    return value is True or str(value).strip().upper() in {"TRUE", "1", "YES"}
