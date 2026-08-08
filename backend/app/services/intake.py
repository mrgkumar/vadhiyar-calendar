from __future__ import annotations

import json
import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.domain.entities import ClientCreateInput
from app.models.enums import IntakeRequestType, IntakeStatus, RecordState, TaskRelatedEntityType, TaskStatus
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService
from app.services.events import EventCreate, EventService
from app.services.tasks import TaskCreate, TaskService


class IntakeImportResult(BaseModel):
    source_id: str
    preview: bool
    received: int
    accepted: int
    written: int
    warnings: list[str] = Field(default_factory=list)


class IntakeReviewResult(BaseModel):
    intake_request_id: UUID
    version: int
    status: IntakeStatus
    promoted_entity_refs: list[dict[str, str]] = Field(default_factory=list)
    replayed: bool = False


class IntakeNotFoundError(KeyError):
    pass


class IntakeValidationError(ValueError):
    pass


class IntakeService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        self._require_admin(user)
        return [dict(row) for row in self.repository.list_rows("IntakeRequests") if not row.get("DeletedAt")]

    def get(self, user: ApplicationUser, intake_request_id: UUID) -> dict[str, Any] | None:
        self._require_admin(user)
        row = self.repository.get_row("IntakeRequests", intake_request_id)
        return row if row and not row.get("DeletedAt") else None

    def import_records(self, user: ApplicationUser, source_id: str, records: list[dict[str, Any]], *, apply: bool,
                       request_id: UUID, now: datetime | None = None) -> IntakeImportResult:
        self._require_admin(user)
        warnings: list[str] = []
        normalized: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for index, source in enumerate(records):
            try:
                row = self._normalize(source, source_id, index)
                if row["IntakeRequestID"] in seen_ids:
                    warnings.append(f"record {index}: duplicate source response in this import was skipped")
                    continue
                seen_ids.add(row["IntakeRequestID"])
                child_request_id = uuid5(NAMESPACE_URL, f"{request_id}/{row['IntakeRequestID']}")
                existing = self.repository.get_row("IntakeRequests", UUID(row["IntakeRequestID"]))
                if existing and not existing.get("DeletedAt") and self.repository.get_processed(child_request_id) is None:
                    warnings.append(f"record {index}: source response already exists and was skipped")
                    continue
                normalized.append(row)
            except IntakeValidationError as error:
                warnings.append(f"record {index}: {error}")
        if not apply:
            return IntakeImportResult(source_id=source_id, preview=True, received=len(records), accepted=len(normalized), written=0, warnings=warnings)
        requests = [MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/{row['IntakeRequestID']}"), user_id=user.user_id,
                      user_email=user.email, action="intake.import", entity_type="IntakeRequests", entity_id=UUID(row["IntakeRequestID"]),
                      operation="CREATE", record=row) for row in normalized]
        if requests and self.repository.get_processed(requests[0].request_id) is not None:
            return IntakeImportResult(source_id=source_id, preview=False, received=len(records), accepted=len(normalized), written=len(requests), warnings=warnings)
        if requests:
            self.repository.apply_batch(requests, now=now)
        return IntakeImportResult(source_id=source_id, preview=False, received=len(records), accepted=len(normalized), written=len(requests), warnings=warnings)

    def review(self, user: ApplicationUser, intake_request_id: UUID, action: str, mapped_fields: dict[str, Any], *, expected_version: int,
               request_id: UUID, now: datetime | None = None) -> IntakeReviewResult:
        self._require_admin(user)
        row = self.repository.get_row("IntakeRequests", intake_request_id)
        if row is None or row.get("DeletedAt"):
            raise IntakeNotFoundError(intake_request_id)
        action = action.upper()
        intent_fingerprint = self._review_intent_fingerprint(user, intake_request_id, action, mapped_fields, expected_version)
        prior = self.repository.get_processed(request_id)
        if prior is not None:
            replay_request = MutationRequest(
                request_id=request_id, user_id=user.user_id, user_email=user.email,
                action=f"intake.{action.lower()}", entity_type="IntakeRequests", entity_id=intake_request_id,
                operation="UPDATE", record={"IntakeStatus": prior.record.get("IntakeStatus"),
                                             "ReviewedBy": prior.record.get("ReviewedBy"),
                                             "ReviewedAt": prior.record.get("ReviewedAt"),
                                             "PromotedEntityRefsJSON": prior.record.get("PromotedEntityRefsJSON") or []},
                expected_version=max(1, prior.version - 1), idempotency_fingerprint_override=intent_fingerprint,
            )
            result = self.repository.apply(replay_request, now=now)
            return IntakeReviewResult(intake_request_id=intake_request_id, version=result.version,
                                      status=IntakeStatus(str(result.record.get("IntakeStatus"))),
                                      promoted_entity_refs=result.record.get("PromotedEntityRefsJSON") or [], replayed=result.replayed)
        current_status = IntakeStatus(str(row.get("IntakeStatus", IntakeStatus.NEW.value)))
        if action == "REVIEW":
            if current_status is not IntakeStatus.NEW:
                raise IntakeValidationError("only NEW intake requests can be marked in review")
            status_value, refs = IntakeStatus.IN_REVIEW, []
        elif action == "REJECT":
            if current_status not in {IntakeStatus.NEW, IntakeStatus.IN_REVIEW}:
                raise IntakeValidationError("only NEW or IN_REVIEW intake requests can be rejected")
            status_value, refs = IntakeStatus.REJECTED, []
        elif action == "PROMOTE":
            if current_status is not IntakeStatus.IN_REVIEW:
                raise IntakeValidationError("only IN_REVIEW intake requests can be promoted")
            refs = self._promote(user, row, mapped_fields, request_id=request_id, now=now)
            status_value = IntakeStatus.PROMOTED
        else:
            raise IntakeValidationError("review action must be REVIEW, REJECT, or PROMOTE")
        result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action=f"intake.{action.lower()}", entity_type="IntakeRequests", entity_id=intake_request_id, operation="UPDATE",
            record={"IntakeStatus": status_value.value, "ReviewedBy": str(user.user_id),
                    "ReviewedAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat(), "PromotedEntityRefsJSON": refs},
            expected_version=expected_version, idempotency_fingerprint_override=intent_fingerprint), now=now)
        return IntakeReviewResult(intake_request_id=intake_request_id, version=result.version, status=status_value,
                                  promoted_entity_refs=refs, replayed=result.replayed)

    def _promote(self, user: ApplicationUser, row: dict[str, Any], fields: dict[str, Any], *, request_id: UUID,
                 now: datetime | None) -> list[dict[str, str]]:
        kind = IntakeRequestType(str(row["RequestType"]))
        if kind is IntakeRequestType.NEW_CLIENT:
            contacts = fields.get("contacts") or []
            try:
                data = ClientCreateInput(display_name=fields.get("displayName"), family_name=fields.get("familyName"),
                    record_state=RecordState(str(fields.get("recordState", "INCOMPLETE"))), contacts=contacts)
            except Exception as error:
                raise IntakeValidationError(f"client promotion validation failed: {error}") from error
            result = ClientCreationService(self.repository).create(data, request_id=uuid5(NAMESPACE_URL, f"{request_id}/client"),
                user_id=user.user_id, user_email=user.email, now=now)
            return [{"entityType": "CLIENT", "entityId": str(result.client_id)}]
        if kind is IntakeRequestType.NEW_EVENT:
            try:
                data = EventCreate.model_validate(fields)
            except Exception as error:
                raise IntakeValidationError(f"event promotion validation failed: {error}") from error
            result = EventService(self.repository).create(user, data, request_id=uuid5(NAMESPACE_URL, f"{request_id}/event"), now=now)
            return [{"entityType": "EVENT", "entityId": str(result.event_id)}]
        if kind is IntakeRequestType.UPDATE_REQUEST:
            client_value = fields.get("clientId") or fields.get("client_id")
            title = str(fields.get("title") or "").strip()
            if not client_value:
                raise IntakeValidationError("update-request promotion requires an existing clientId")
            if not title:
                raise IntakeValidationError("update-request promotion requires a task title")
            try:
                client_id = UUID(str(client_value))
                data = TaskCreate(
                    related_entity_type=TaskRelatedEntityType.CLIENT,
                    related_entity_id=client_id,
                    title=title,
                    task_status=TaskStatus.OPEN,
                    is_blocking=bool(fields.get("isBlocking", fields.get("is_blocking", False))),
                    waiting_on=fields.get("waitingOn", fields.get("waiting_on")),
                    note=fields.get("note"),
                )
                result = TaskService(self.repository).create(
                    user, data, request_id=uuid5(NAMESPACE_URL, f"{request_id}/task"), now=now,
                )
            except IntakeValidationError:
                raise
            except Exception as error:
                raise IntakeValidationError(f"update-request promotion validation failed: {error}") from error
            return [{"entityType": "TASK", "entityId": str(result.task_id)}]
        raise IntakeValidationError("UPDATE_REQUEST promotion requires an explicit domain workflow")

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may access intake requests")

    @staticmethod
    def _review_intent_fingerprint(user: ApplicationUser, intake_request_id: UUID, action: str,
                                   mapped_fields: dict[str, Any], expected_version: int) -> str:
        payload = {"operation": "INTAKE_REVIEW", "user_id": str(user.user_id),
                   "intake_request_id": str(intake_request_id), "action": action,
                   "mapped_fields": mapped_fields, "expected_version": expected_version}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()

    @staticmethod
    def _normalize(source: dict[str, Any], source_id: str, index: int) -> dict[str, Any]:
        request_type = str(source.get("requestType") or source.get("RequestType") or "").upper()
        if request_type not in {item.value for item in IntakeRequestType}:
            raise IntakeValidationError("requestType is required and must be a supported intake type")
        intake_id = uuid5(NAMESPACE_URL, f"vadhiyar/intake/{source_id}/{source.get('sourceResponseId', index)}")
        timestamp = datetime.now(UTC).isoformat()
        return {"IntakeRequestID": str(intake_id), "SourceID": source_id, "SourceResponseID": str(source.get("sourceResponseId") or index),
            "RequestType": request_type, "SubmitterName": source.get("submitterName"), "SubmitterContact": source.get("submitterContact"),
            "ClientName": source.get("clientName"), "EventTypeText": source.get("eventTypeText"), "RequestedDate": source.get("requestedDate"),
            "RequestedTime": source.get("requestedTime"), "Location": source.get("location"), "PreferredLanguage": source.get("preferredLanguage"),
            "Notes": source.get("notes"), "RawPayloadJSON": source, "IntakeStatus": IntakeStatus.NEW.value, "ReviewedBy": None,
            "ReviewedAt": None, "PromotedEntityRefsJSON": [], "Version": 1, "CreatedAt": timestamp, "CreatedBy": "system",
            "UpdatedAt": timestamp, "UpdatedBy": "system", "DeletedAt": None}


class IntakeServiceUnavailable(RuntimeError):
    pass


class UnavailableIntakeService:
    def list(self, *args, **kwargs): raise IntakeServiceUnavailable("authoritative intake repository is not configured")
    def get(self, *args, **kwargs): raise IntakeServiceUnavailable("authoritative intake repository is not configured")
    def import_records(self, *args, **kwargs): raise IntakeServiceUnavailable("authoritative intake repository is not configured")
    def review(self, *args, **kwargs): raise IntakeServiceUnavailable("authoritative intake repository is not configured")
