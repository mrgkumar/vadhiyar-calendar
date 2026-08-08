from __future__ import annotations

from typing import Any
from uuid import uuid4

from app.auth.models import ApplicationUser
from app.models.enums import RecordState, Role
from app.repositories.google_transactional import GoogleSheetsTransactionalRepository, GoogleWorkbookDriftError
from app.repositories.sheet_schema import SheetSchema
from app.repositories.transactional import IdempotencyConflict, MutationRequest, MutationResult, RepositoryVersionConflict, TransactionalInMemorySheetsRepository


class Request:
    def __init__(self, result): self.result = result
    def execute(self): return self.result


class Values:
    def __init__(self, values): self.values = values
    def get(self, **kwargs): return Request({"values": self.values[kwargs["range"].split("!")[0].strip("'")]})


class DriftingValues(Values):
    def __init__(self, values, drift_after: int, drift_row: list[str]) -> None:
        super().__init__(values)
        self.calls = 0
        self.drift_after = drift_after
        self.drift_row = drift_row

    def get(self, **kwargs):
        self.calls += 1
        if self.calls == self.drift_after:
            self.values["Clients"].append(self.drift_row)
        return super().get(**kwargs)


class Sheets:
    def __init__(self, values, titles): self.values_api, self.titles, self.batch = Values(values), titles, None
    def values(self): return self.values_api
    def get(self, **kwargs): return Request({"sheets": [{"properties": {"title": title, "sheetId": index + 1}} for index, title in enumerate(self.titles)]})
    def batchUpdate(self, **kwargs): self.batch = kwargs; return Request({})


class Service:
    def __init__(self, sheets): self.sheets_api = sheets
    def spreadsheets(self): return self.sheets_api


def test_transactional_adapter_preflights_and_emits_one_batch_update() -> None:
    schema = SheetSchema({
        "Clients": ["ClientID", "DisplayName", "FamilyName", "PreferredLanguage", "PreferredContactMethod", "AddressLine", "Locality", "City", "PostalCode", "MapsURL", "GeneralNotes", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "DeletedAt"],
        "AuditLog": ["AuditID", "Timestamp", "UserID", "UserEmail", "Action", "EntityType", "EntityID", "PreviousValueJSON", "NewValueJSON", "RequestID", "Source"],
        "SyncChanges": ["ChangeSeq", "AudienceKind", "AudienceID", "EntityType", "EntityID", "Operation", "RecordVersion", "DetailVersion", "PayloadJSON", "ChangedAt", "RequestID"],
        "ProcessedRequests": ["RequestID", "UserID", "Action", "EntityType", "EntityID", "ResultStatus", "ResultJSON", "RequestFingerprint", "ProcessedAt", "ExpiresAt"],
    })
    values = {name: [columns] for name, columns in schema.worksheets.items()}
    sheets = Sheets(values, list(schema.worksheets))
    repo = GoogleSheetsTransactionalRepository("fixture", Service(sheets), schema)
    user = ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)
    client_id, request_id = uuid4(), uuid4()
    record = dict(zip(schema.worksheets["Clients"], [str(client_id), "Fictional", "", "", "", "", "", "", "", "", "", RecordState.ACTIVE.value, 1, "now", str(user.user_id), "now", str(user.user_id), None], strict=True))
    result = repo.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email, action="client.create", entity_type="Clients", entity_id=client_id, operation="CREATE", record=record))
    assert result.version == 1
    assert sheets.batch is not None
    assert len(sheets.batch["body"]["requests"]) == 4


def test_transactional_adapter_exposes_sync_read_seam() -> None:
    schema = SheetSchema({
        "SyncChanges": ["ChangeSeq", "AudienceKind", "AudienceID", "EntityType", "EntityID", "Operation", "RecordVersion", "DetailVersion", "PayloadJSON", "ChangedAt", "RequestID"],
        "ProcessedRequests": ["RequestID", "UserID", "Action", "EntityType", "EntityID", "ResultStatus", "ResultJSON", "RequestFingerprint", "ProcessedAt", "ExpiresAt"],
    })
    values = {
        "SyncChanges": [schema.worksheets["SyncChanges"], ["3", "ALL", "", "Clients", str(uuid4()), "UPSERT", "1", "1", "{}", "now", str(uuid4())]],
        "ProcessedRequests": [schema.worksheets["ProcessedRequests"]],
    }
    repo = GoogleSheetsTransactionalRepository("fixture", Service(Sheets(values, list(schema.worksheets))), schema)
    assert len(repo.list_changes(after_sequence=2)) == 1
    assert repo.list_changes(after_sequence=3) == []
    assert repo.get_processed(uuid4()) is None


def test_google_preflight_rejects_reused_request_id_with_changed_body() -> None:
    entity_id, request_id = uuid4(), uuid4()
    request = MutationRequest(request_id=request_id, action="client.create", entity_type="Clients", entity_id=entity_id,
                              operation="CREATE", record={"ClientID": str(entity_id), "DisplayName": "Fictional"})
    result = MutationResult(request_id=request_id, entity_type="Clients", entity_id=entity_id,
                            operation="CREATE", record=request.record, version=1)
    snapshot = {"ProcessedRequests": {"rows": [{"RequestID": str(request_id), "ResultJSON": result.model_dump_json(),
                                                  "RequestFingerprint": TransactionalInMemorySheetsRepository._fingerprint(request)}]}}
    changed = request.model_copy(update={"record": {**request.record, "DisplayName": "Changed Fictional"}})
    try:
        GoogleSheetsTransactionalRepository._prior_results(snapshot, [changed])
    except IdempotencyConflict:
        pass
    else:
        raise AssertionError("changed request body unexpectedly replayed")


def test_transactional_adapter_rejects_stale_version_before_google_write() -> None:
    columns = ["ClientID", "DisplayName", "FamilyName", "PreferredLanguage", "PreferredContactMethod", "AddressLine", "Locality", "City", "PostalCode", "MapsURL", "GeneralNotes", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "DeletedAt"]
    schema = SheetSchema({
        "Clients": columns,
        "AuditLog": ["AuditID", "Timestamp", "UserID", "UserEmail", "Action", "EntityType", "EntityID", "PreviousValueJSON", "NewValueJSON", "RequestID", "Source"],
        "SyncChanges": ["ChangeSeq", "AudienceKind", "AudienceID", "EntityType", "EntityID", "Operation", "RecordVersion", "DetailVersion", "PayloadJSON", "ChangedAt", "RequestID"],
        "ProcessedRequests": ["RequestID", "UserID", "Action", "EntityType", "EntityID", "ResultStatus", "ResultJSON", "RequestFingerprint", "ProcessedAt", "ExpiresAt"],
    })
    client_id = uuid4()
    row = [str(client_id), "Fictional Client", "", "", "", "", "", "", "", "", "", RecordState.ACTIVE.value, "3", "now", "fixture", "now", "fixture", ""]
    values = {name: [schema.worksheets[name]] for name in schema.worksheets}
    values["Clients"].append(row)
    sheets = Sheets(values, list(schema.worksheets))
    repo = GoogleSheetsTransactionalRepository("fixture", Service(sheets), schema)
    request = MutationRequest(
        request_id=uuid4(), entity_type="Clients", entity_id=client_id,
        operation="UPDATE", action="client.update", expected_version=2,
        record={"DisplayName": "Changed Fictional Client"},
    )
    try:
        repo.apply(request)
    except RepositoryVersionConflict:
        pass
    else:
        raise AssertionError("stale mutation unexpectedly succeeded")
    assert sheets.batch is None


def test_transactional_adapter_fails_closed_when_workbook_drifts_before_write() -> None:
    columns = ["ClientID", "DisplayName", "FamilyName", "PreferredLanguage", "PreferredContactMethod", "AddressLine", "Locality", "City", "PostalCode", "MapsURL", "GeneralNotes", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "DeletedAt"]
    schema = SheetSchema({
        "Clients": columns,
        "AuditLog": ["AuditID", "Timestamp", "UserID", "UserEmail", "Action", "EntityType", "EntityID", "PreviousValueJSON", "NewValueJSON", "RequestID", "Source"],
        "SyncChanges": ["ChangeSeq", "AudienceKind", "AudienceID", "EntityType", "EntityID", "Operation", "RecordVersion", "DetailVersion", "PayloadJSON", "ChangedAt", "RequestID"],
        "ProcessedRequests": ["RequestID", "UserID", "Action", "EntityType", "EntityID", "ResultStatus", "ResultJSON", "RequestFingerprint", "ProcessedAt", "ExpiresAt"],
    })
    drift_id = uuid4()
    drift_row = [str(drift_id), "External Fictional Edit", "", "", "", "", "", "", "", "", "", RecordState.ACTIVE.value, "1", "now", "fixture", "now", "fixture", ""]
    values = {name: [schema.worksheets[name]] for name in schema.worksheets}
    drifting_values = DriftingValues(values, drift_after=len(schema.worksheets) + 1, drift_row=drift_row)
    sheets = Sheets(values, list(schema.worksheets))
    sheets.values_api = drifting_values
    repo = GoogleSheetsTransactionalRepository("fixture", Service(sheets), schema)
    user = ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)
    client_id = uuid4()
    record = dict(zip(columns, [str(client_id), "New Fictional Client", "", "", "", "", "", "", "", "", "", RecordState.ACTIVE.value, 1, "now", str(user.user_id), "now", str(user.user_id), None], strict=True))
    request = MutationRequest(request_id=uuid4(), user_id=user.user_id, user_email=user.email, action="client.create", entity_type="Clients", entity_id=client_id, operation="CREATE", record=record)

    try:
        repo.apply(request)
    except GoogleWorkbookDriftError:
        pass
    else:
        raise AssertionError("workbook drift unexpectedly proceeded to write")
    assert sheets.batch is None
