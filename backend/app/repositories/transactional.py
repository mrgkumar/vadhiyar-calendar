from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from app.models.enums import SyncOperation
from app.repositories.sheet_schema import InMemorySheetRepository, SheetSchemaError


class RepositoryVersionConflict(ValueError):
    """Optimistic concurrency failure for an authoritative row."""


class IdempotencyConflict(ValueError):
    """A RequestID was reused with a different mutation body."""


class MutationRequest(BaseModel):
    request_id: UUID
    user_id: UUID | None = None
    user_email: str | None = None
    action: str = Field(min_length=1)
    entity_type: str
    entity_id: UUID
    operation: Literal["CREATE", "UPDATE", "DELETE", "REVOKE"]
    record: dict[str, Any]
    expected_version: int | None = Field(default=None, ge=1)
    audience_kind: str = "ALL"
    audience_id: UUID | None = None
    source: str = "API"
    idempotency_fingerprint_override: str | None = Field(default=None, exclude=True)


class MutationResult(BaseModel):
    request_id: UUID
    entity_type: str
    entity_id: UUID
    operation: str
    record: dict[str, Any]
    version: int
    replayed: bool = False


class TransactionalInMemorySheetsRepository(InMemorySheetRepository):
    """Credential-free transaction seam for the future batched Sheets adapter.

    A successful mutation atomically records the row, audit evidence, sync delta,
    and idempotency result in this in-memory implementation. The production
    adapter must preserve these invariants in its Sheets batch/update strategy.
    """

    ID_COLUMNS = {
        "Clients": "ClientID",
        "Events": "EventID",
        "Tasks": "TaskID",
        "EventAssignments": "AssignmentID",
        "EventSeries": "EventSeriesID",
        "Users": "UserID",
        "Colleagues": "ColleagueID",
        "ClientContacts": "ClientContactID",
        "ColleagueContacts": "ColleagueContactID",
        "ClientImportantDates": "ClientImportantDateID",
        "EventTypes": "EventTypeID",
        "PanchangamDates": "PanchangamDateID",
        "ConflictRules": "RuleID",
        "DetectedConflicts": "ConflictID",
        "OutreachLog": "OutreachID",
        "IntakeRequests": "IntakeRequestID",
        "CalendarSyncQueue": "QueueID",
    }

    def __init__(self, workbook: dict[str, dict[str, Any]] | None = None, schema: SheetSchema | None = None) -> None:
        super().__init__(workbook, schema)
        self._processed: dict[UUID, tuple[str, MutationResult]] = {}
        self._change_seq = max(
            (int(row.get("ChangeSeq", 0)) for row in self.list_rows("SyncChanges") if row.get("ChangeSeq") not in (None, "")),
            default=0,
        )

    def apply(self, request: MutationRequest, *, now: datetime | None = None) -> MutationResult:
        timestamp = (now or datetime.now(UTC)).astimezone(UTC)
        fingerprint = self._fingerprint(request)
        prior = self._processed.get(request.request_id)
        if prior:
            if prior[0] != fingerprint:
                raise IdempotencyConflict("RequestID was already used for a different mutation")
            return prior[1].model_copy(update={"replayed": True})

        sheet = request.entity_type
        id_column = self.ID_COLUMNS.get(sheet)
        if not id_column:
            raise SheetSchemaError(f"mutation identity is not configured for {sheet}")
        self._require_sheet(sheet)
        rows = self._rows_by_id(sheet, id_column)
        existing = rows.get(str(request.entity_id))
        if request.operation == "CREATE":
            if existing and not existing.get("DeletedAt"):
                raise RepositoryVersionConflict("cannot create an existing active record")
            if request.expected_version is not None:
                raise RepositoryVersionConflict("CREATE must not include an expected version")
            new_record = dict(request.record)
            version = 1
        else:
            if existing is None:
                raise KeyError(f"record {request.entity_id} does not exist")
            current_version = int(existing.get("Version", 1))
            if request.expected_version != current_version:
                raise RepositoryVersionConflict(
                    f"expected version {request.expected_version}, current version {current_version}"
                )
            new_record = dict(existing)
            if request.operation in {"UPDATE"}:
                new_record.update(request.record)
            else:
                new_record.update(request.record)
                if "DeletedAt" in new_record:
                    new_record["DeletedAt"] = timestamp.isoformat()
                if "RecordState" in new_record:
                    new_record["RecordState"] = "ARCHIVED"
            version = current_version + 1
        new_record[id_column] = str(request.entity_id)
        if "Version" in self.schema.worksheets[sheet]:
            new_record["Version"] = version
        if "UpdatedAt" in new_record:
            new_record["UpdatedAt"] = timestamp.isoformat()
        self.schema.validate_record(sheet, new_record)

        # Build all evidence before mutating any store: a validation failure has no writes.
        result = MutationResult(request_id=request.request_id, entity_type=sheet,
                                entity_id=request.entity_id, operation=request.operation,
                                record=new_record, version=version)
        audit = self._audit_row(request, existing, new_record, timestamp)
        change = self._change_row(request, new_record, version, timestamp)
        processed = self._processed_row(request, result, timestamp)
        self._append_internal("AuditLog", audit)
        self._append_internal("SyncChanges", change)
        self._append_internal("ProcessedRequests", processed)
        self._replace_row(sheet, id_column, new_record)
        self._processed[request.request_id] = (fingerprint, result)
        return result

    def apply_batch(self, requests: list[MutationRequest], *, now: datetime | None = None) -> list[MutationResult]:
        """Apply related mutations as one local transaction, including evidence."""
        workbook_snapshot = deepcopy(self._workbook)
        processed_snapshot = deepcopy(self._processed)
        sequence_snapshot = self._change_seq
        try:
            return [self.apply(request, now=now) for request in requests]
        except Exception:
            self._workbook = workbook_snapshot
            self._processed = processed_snapshot
            self._change_seq = sequence_snapshot
            raise

    def list_changes(self, after_sequence: int = 0) -> list[dict[str, Any]]:
        return sorted(
            (row for row in self.list_rows("SyncChanges") if int(row["ChangeSeq"]) > after_sequence),
            key=lambda row: int(row["ChangeSeq"]),
        )

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None:
        id_column = self.ID_COLUMNS.get(sheet)
        if not id_column:
            raise SheetSchemaError(f"mutation identity is not configured for {sheet}")
        self._require_sheet(sheet)
        row = self._rows_by_id(sheet, id_column).get(str(entity_id))
        return dict(row) if row else None

    def get_processed(self, request_id: UUID) -> MutationResult | None:
        prior = self._processed.get(request_id)
        return prior[1] if prior else None

    def _replace_row(self, sheet: str, id_column: str, record: dict[str, Any]) -> None:
        rows = self._workbook[sheet]["rows"]
        for index, existing in enumerate(rows):
            if str(existing.get(id_column)) == str(record[id_column]):
                rows[index] = dict(record)
                return
        rows.append(dict(record))

    def _append_internal(self, sheet: str, record: dict[str, Any]) -> None:
        self.schema.validate_record(sheet, record)
        self._workbook[sheet]["rows"].append(record)

    def _rows_by_id(self, sheet: str, id_column: str) -> dict[str, dict[str, Any]]:
        return {str(row[id_column]): row for row in self._workbook[sheet]["rows"] if row.get(id_column) is not None}

    def _audit_row(self, request: MutationRequest, previous: dict[str, Any] | None,
                   current: dict[str, Any], timestamp: datetime) -> dict[str, Any]:
        return {
            "AuditID": str(uuid4()), "Timestamp": timestamp.isoformat(),
            "UserID": str(request.user_id) if request.user_id else "",
            "UserEmail": request.user_email or "", "Action": request.action,
            "EntityType": request.entity_type, "EntityID": str(request.entity_id),
            "PreviousValueJSON": json.dumps(previous or {}, sort_keys=True, default=str),
            "NewValueJSON": json.dumps(current, sort_keys=True, default=str),
            "RequestID": str(request.request_id), "Source": request.source,
        }

    def _change_row(self, request: MutationRequest, current: dict[str, Any], version: int,
                    timestamp: datetime) -> dict[str, Any]:
        self._change_seq += 1
        operation = SyncOperation.REVOKE.value if request.operation == "REVOKE" else (
            SyncOperation.DELETE.value if request.operation == "DELETE" else SyncOperation.UPSERT.value
        )
        return {
            "ChangeSeq": self._change_seq, "AudienceKind": request.audience_kind,
            "AudienceID": str(request.audience_id) if request.audience_id else "",
            "EntityType": request.entity_type, "EntityID": str(request.entity_id),
            "Operation": operation, "RecordVersion": version, "DetailVersion": version,
            "PayloadJSON": json.dumps(current, sort_keys=True, default=str),
            "ChangedAt": timestamp.isoformat(), "RequestID": str(request.request_id),
        }

    @staticmethod
    def _processed_row(request: MutationRequest, result: MutationResult,
                       timestamp: datetime) -> dict[str, Any]:
        return {
            "RequestID": str(request.request_id), "UserID": str(request.user_id) if request.user_id else "",
            "Action": request.action, "EntityType": request.entity_type,
            "EntityID": str(request.entity_id), "ResultStatus": "ACCEPTED",
            "ResultJSON": result.model_dump_json(), "RequestFingerprint": TransactionalInMemorySheetsRepository._fingerprint(request),
            "ProcessedAt": timestamp.isoformat(),
            "ExpiresAt": "",
        }

    @staticmethod
    def _fingerprint(request: MutationRequest) -> str:
        if request.idempotency_fingerprint_override:
            return request.idempotency_fingerprint_override
        payload = request.model_dump(mode="json")
        # These fields are assigned by the service/repository, so a retried
        # request reconstructed at a later time must still identify the same
        # mutation. Client-supplied mutation fields remain part of the hash.
        record = payload.get("record")
        if isinstance(record, dict):
            for key in ("CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "AssignedAt", "RespondedAt",
                        "AuthorizationVersion", "AssistantCoverageStatus", "ReadinessStatus", "ReadinessReasonJSON",
                        "ClientConfirmationStatus", "CalendarProjectionRequired", "CalendarSyncStatus",
                        "SeriesHealthStatus", "SeriesHealthReasonJSON", "LastCalculatedAt", "LastGeneratedAt",
                        "LastOperationalCalculatedAt", "ImportedAt", "LaunchedAt", "ReviewedAt", "Version", "DeletedAt"):
                record.pop(key, None)
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
