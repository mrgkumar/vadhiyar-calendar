from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.domain.entities import ClientCreateInput, normalize_phone
from app.models.enums import ClientConfirmationStatus, EventLifecycleStatus, IntakeRequestType, IntakeStatus, RecordState, RecurrenceMode
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.colleagues import ColleagueCreate, ColleagueMutationService
from app.services.events import EventCreate, EventService
from app.services.series import EventSeriesCreate, SeriesService


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


class MigrationIssue(BaseModel):
    entity_type: str
    source_index: int
    code: str
    explanation: str


class MigrationPreview(BaseModel):
    clients_ready: int = 0
    colleagues_ready: int = 0
    events_ready: int = 0
    series_ready: int = 0
    incomplete_for_review: int = 0
    issues: list[MigrationIssue] = Field(default_factory=list)


class MigrationApplyResult(BaseModel):
    preview: MigrationPreview
    clients_written: int
    colleagues_written: int
    intake_rows_written: int
    events_written: int = 0
    series_written: int = 0


class LegacyMigrationService:
    """Normalize a JSON export without treating it as authoritative input.

    The planner is deliberately conservative: missing values become review
    issues, not fabricated defaults. Apply writes valid aggregates and places
    incomplete client records in the quarantined intake queue.
    """

    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def preview(self, source: dict[str, Any]) -> MigrationPreview:
        result = MigrationPreview()
        duplicate_clients = self._duplicate_client_indices(source.get("clients", []))
        for index, item in enumerate(source.get("clients", [])):
            try:
                self._client(item)
                if index in duplicate_clients:
                    raise ValueError("duplicate normalized phone requires review")
                result.clients_ready += 1
            except ValueError as error:
                result.incomplete_for_review += 1
                result.issues.append(MigrationIssue(entity_type="CLIENT", source_index=index, code="DUPLICATE" if index in duplicate_clients else "INCOMPLETE", explanation=str(error)))
        for index, item in enumerate(source.get("colleagues", [])):
            if not str(item.get("displayName") or item.get("name") or "").strip():
                result.issues.append(MigrationIssue(entity_type="COLLEAGUE", source_index=index, code="DISPLAY_NAME_REQUIRED", explanation="A colleague display name is required."))
            else:
                result.colleagues_ready += 1
        for index, item in enumerate(source.get("events", [])):
            try:
                self._event(item)
            except ValueError as error:
                result.incomplete_for_review += 1
                result.issues.append(MigrationIssue(entity_type="EVENT", source_index=index, code="INVALID_OR_INCOMPLETE", explanation=str(error)))
            else:
                result.events_ready += 1
        for index, item in enumerate(source.get("series", [])):
            try:
                self._series(item)
            except ValueError as error:
                result.incomplete_for_review += 1
                result.issues.append(MigrationIssue(entity_type="EVENT_SERIES", source_index=index, code="REQUIRED_FIELD_MISSING", explanation=str(error)))
            else:
                result.series_ready += 1
        return result

    def apply(self, user: ApplicationUser, source: dict[str, Any], *, request_id: UUID, now: datetime | None = None) -> MigrationApplyResult:
        if not is_admin(user):
            raise PermissionError("only administrators may apply legacy migration")
        preview = self.preview(source)
        clients_written = colleagues_written = intake_written = events_written = series_written = 0
        client_service = ClientCreationService(self.repository)
        colleague_service = ColleagueMutationService(self.repository)
        for index, item in enumerate(source.get("clients", [])):
            if index in self._duplicate_client_indices(source.get("clients", [])):
                intake_written += self._quarantine(user, item, index, request_id=request_id, request_type=IntakeRequestType.NEW_CLIENT, now=now)
                continue
            try:
                data = self._client(item)
            except ValueError:
                intake_id = uuid5(NAMESPACE_URL, f"{request_id}/incomplete-client/{index}")
                timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
                record = {"IntakeRequestID": str(intake_id), "SourceID": "legacy-migration", "SourceResponseID": str(index), "RequestType": IntakeRequestType.NEW_CLIENT.value, "SubmitterName": None, "SubmitterContact": None, "ClientName": item.get("displayName") or item.get("familyName"), "EventTypeText": None, "RequestedDate": None, "RequestedTime": None, "Location": None, "PreferredLanguage": None, "Notes": "Legacy migration requires review.", "RawPayloadJSON": item, "IntakeStatus": IntakeStatus.NEW.value, "ReviewedBy": None, "ReviewedAt": None, "PromotedEntityRefsJSON": [], "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None}
                self.repository.apply(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/intake/{index}"), user_id=user.user_id, user_email=user.email, action="migration.quarantine", entity_type="IntakeRequests", entity_id=intake_id, operation="CREATE", record=record), now=now)
                intake_written += 1
                continue
            client_service.create(data, request_id=uuid5(NAMESPACE_URL, f"{request_id}/client/{index}"), user_id=user.user_id, user_email=user.email, now=now)
            clients_written += 1
        for index, item in enumerate(source.get("colleagues", [])):
            name = str(item.get("displayName") or item.get("name") or "").strip()
            if not name: continue
            colleague_service.create(user, ColleagueCreate(display_name=name, role_description=item.get("roleDescription"), seniority=item.get("seniority"), area=item.get("area"), notes=item.get("notes"), record_state=RecordState(str(item.get("recordState", "ACTIVE")))), request_id=uuid5(NAMESPACE_URL, f"{request_id}/colleague/{index}"), now=now)
            colleagues_written += 1
        event_service = EventService(self.repository)
        for index, item in enumerate(source.get("events", [])):
            try:
                event_service.create(user, self._event(item), request_id=uuid5(NAMESPACE_URL, f"{request_id}/event/{index}"), now=now)
                events_written += 1
            except (ValueError, KeyError):
                intake_written += self._quarantine(user, item, index, request_id=request_id, request_type=IntakeRequestType.NEW_EVENT, now=now)
        series_service = SeriesService(self.repository)
        for index, item in enumerate(source.get("series", [])):
            try:
                series_service.create_series(user, self._series(item), request_id=uuid5(NAMESPACE_URL, f"{request_id}/series/{index}"), now=now)
                series_written += 1
            except (ValueError, KeyError):
                intake_written += self._quarantine(user, item, index, request_id=request_id, request_type=IntakeRequestType.UPDATE_REQUEST, now=now)
        return MigrationApplyResult(preview=preview, clients_written=clients_written, colleagues_written=colleagues_written, intake_rows_written=intake_written, events_written=events_written, series_written=series_written)

    def _quarantine(self, user: ApplicationUser, item: dict[str, Any], index: int, *, request_id: UUID,
                    request_type: IntakeRequestType, now: datetime | None) -> int:
        intake_id = uuid5(NAMESPACE_URL, f"{request_id}/incomplete/{request_type.value}/{index}")
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        record = {"IntakeRequestID": str(intake_id), "SourceID": "legacy-migration", "SourceResponseID": f"{request_type.value}-{index}", "RequestType": request_type.value, "SubmitterName": None, "SubmitterContact": None, "ClientName": item.get("displayName") or item.get("familyName") or item.get("title"), "EventTypeText": item.get("eventTypeText"), "RequestedDate": item.get("startDateTimeUtc") or item.get("startDate"), "RequestedTime": item.get("defaultStartTime"), "Location": item.get("location") or item.get("defaultLocation"), "PreferredLanguage": None, "Notes": "Legacy migration requires review.", "RawPayloadJSON": item, "IntakeStatus": IntakeStatus.NEW.value, "ReviewedBy": None, "ReviewedAt": None, "PromotedEntityRefsJSON": [], "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None}
        self.repository.apply(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/quarantine/{request_type.value}/{index}"), user_id=user.user_id, user_email=user.email, action="migration.quarantine", entity_type="IntakeRequests", entity_id=intake_id, operation="CREATE", record=record), now=now)
        return 1

    @staticmethod
    def _client(item: dict[str, Any]) -> ClientCreateInput:
        contacts = item.get("contacts") or []
        if not any(str(contact.get("contactType") or contact.get("contact_type") or "").upper() == "PHONE" and str(contact.get("contactValue") or contact.get("contact_value") or "").strip() for contact in contacts):
            raise ValueError("at least one usable phone contact is required")
        normalized_contacts = [{"contact_type": contact.get("contactType") or contact.get("contact_type"), "contact_value": contact.get("contactValue") or contact.get("contact_value"), "label": contact.get("label"), "is_primary": contact.get("isPrimary", contact.get("is_primary", False)), "whatsapp_enabled": contact.get("whatsAppEnabled", contact.get("whatsapp_enabled", False))} for contact in contacts]
        return ClientCreateInput(display_name=item.get("displayName") or item.get("display_name"), family_name=item.get("familyName") or item.get("family_name"), record_state=RecordState(str(item.get("recordState", "ACTIVE"))), contacts=normalized_contacts)

    def _duplicate_client_indices(self, items: list[dict[str, Any]]) -> set[int]:
        seen: dict[str, int] = {}
        duplicates: set[int] = set()
        existing_phones = {str(row.get("NormalizedValue")) for row in self.repository.list_rows("ClientContacts") if row.get("ContactType") == "PHONE" and not row.get("DeletedAt")}
        for index, item in enumerate(items):
            for contact in item.get("contacts") or []:
                value = contact.get("contactValue") or contact.get("contact_value")
                if not value:
                    continue
                try:
                    normalized = normalize_phone(str(value))
                except ValueError:
                    continue
                if normalized in seen or normalized in existing_phones:
                    duplicates.add(index)
                else:
                    seen[normalized] = index
        return duplicates

    @staticmethod
    def _event(item: dict[str, Any]) -> EventCreate:
        required = ("clientId", "title", "startDateTimeUtc", "timezone")
        missing = [key for key in required if not item.get(key)]
        if missing:
            raise ValueError(f"Missing: {', '.join(missing)}.")
        return EventCreate(client_id=item["clientId"], event_type_id=item.get("eventTypeId"), title=str(item["title"]), start_datetime_utc=item["startDateTimeUtc"], end_datetime_utc=item.get("endDateTimeUtc"), timezone=str(item["timezone"]), location=item.get("location"), location_pending=_as_bool(item.get("locationPending", not item.get("location"))), maps_url=item.get("mapsUrl"), lifecycle_status=EventLifecycleStatus(str(item.get("lifecycleStatus", "TENTATIVE"))), client_confirmation_status=ClientConfirmationStatus(str(item.get("clientConfirmationStatus", "UNKNOWN"))), requirements=item.get("requirements"), assistant_visible_notes=item.get("assistantVisibleNotes"), internal_notes=item.get("internalNotes"), calendar_projection_required=_as_bool(item.get("calendarProjectionRequired", False)))

    @staticmethod
    def _series(item: dict[str, Any]) -> EventSeriesCreate:
        required = ("clientId", "title", "recurrenceMode", "startDate", "defaultStartTime")
        missing = [key for key in required if not item.get(key)]
        if missing:
            raise ValueError(f"Missing: {', '.join(missing)}.")
        return EventSeriesCreate(client_id=item["clientId"], event_type_id=item.get("eventTypeId"), title=str(item["title"]), recurrence_mode=RecurrenceMode(str(item["recurrenceMode"])), recurrence_config=item.get("recurrenceConfig") or {}, start_date=item["startDate"], end_date=item.get("endDate"), default_start_time=item["defaultStartTime"], default_duration_minutes=int(item.get("defaultDurationMinutes", 60)), default_location=item.get("defaultLocation"), default_maps_url=item.get("defaultMapsUrl"), default_requirements=item.get("defaultRequirements"))
