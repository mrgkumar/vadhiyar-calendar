from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.domain.entities import ClientCreateInput
from app.models.enums import IntakeRequestType, IntakeStatus, RecordState
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.colleagues import ColleagueCreate, ColleagueMutationService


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
        for index, item in enumerate(source.get("clients", [])):
            try:
                self._client(item)
                result.clients_ready += 1
            except ValueError as error:
                result.incomplete_for_review += 1
                result.issues.append(MigrationIssue(entity_type="CLIENT", source_index=index, code="INCOMPLETE", explanation=str(error)))
        for index, item in enumerate(source.get("colleagues", [])):
            if not str(item.get("displayName") or item.get("name") or "").strip():
                result.issues.append(MigrationIssue(entity_type="COLLEAGUE", source_index=index, code="DISPLAY_NAME_REQUIRED", explanation="A colleague display name is required."))
            else:
                result.colleagues_ready += 1
        for index, item in enumerate(source.get("events", [])):
            missing = [key for key in ("clientId", "title", "startDateTimeUtc", "timezone") if not item.get(key)]
            if missing:
                result.issues.append(MigrationIssue(entity_type="EVENT", source_index=index, code="REQUIRED_FIELD_MISSING", explanation=f"Missing: {', '.join(missing)}."))
            else:
                result.events_ready += 1
        for index, item in enumerate(source.get("series", [])):
            missing = [key for key in ("clientId", "title", "recurrenceMode", "startDate", "defaultStartTime") if not item.get(key)]
            if missing:
                result.issues.append(MigrationIssue(entity_type="EVENT_SERIES", source_index=index, code="REQUIRED_FIELD_MISSING", explanation=f"Missing: {', '.join(missing)}."))
            else:
                result.series_ready += 1
        return result

    def apply(self, user: ApplicationUser, source: dict[str, Any], *, request_id: UUID, now: datetime | None = None) -> MigrationApplyResult:
        preview = self.preview(source)
        clients_written = colleagues_written = intake_written = 0
        client_service = ClientCreationService(self.repository)
        colleague_service = ColleagueMutationService(self.repository)
        for index, item in enumerate(source.get("clients", [])):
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
        return MigrationApplyResult(preview=preview, clients_written=clients_written, colleagues_written=colleagues_written, intake_rows_written=intake_written)

    @staticmethod
    def _client(item: dict[str, Any]) -> ClientCreateInput:
        contacts = item.get("contacts") or []
        if not any(str(contact.get("contactType") or contact.get("contact_type") or "").upper() == "PHONE" and str(contact.get("contactValue") or contact.get("contact_value") or "").strip() for contact in contacts):
            raise ValueError("at least one usable phone contact is required")
        normalized_contacts = [{"contact_type": contact.get("contactType") or contact.get("contact_type"), "contact_value": contact.get("contactValue") or contact.get("contact_value"), "label": contact.get("label"), "is_primary": contact.get("isPrimary", contact.get("is_primary", False)), "whatsapp_enabled": contact.get("whatsAppEnabled", contact.get("whatsapp_enabled", False))} for contact in contacts]
        return ClientCreateInput(display_name=item.get("displayName") or item.get("display_name"), family_name=item.get("familyName") or item.get("family_name"), record_state=RecordState(str(item.get("recordState", "ACTIVE"))), contacts=normalized_contacts)
