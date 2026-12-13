from copy import deepcopy
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.repositories.transactional import (
    IdempotencyConflict,
    MutationRequest,
    RepositoryVersionConflict,
    TransactionalInMemorySheetsRepository,
)


def client_row(client_id: str) -> dict[str, object]:
    return {
        "ClientID": client_id, "DisplayName": "Fictional Client", "FamilyName": None,
        "PreferredLanguage": None, "PreferredContactMethod": None, "AddressLine": None,
        "Locality": "Fictional Locality", "City": "Fictional City", "PostalCode": None,
        "MapsURL": None, "GeneralNotes": None, "PanchangamRitualProfileJSON": "{}", "RecordState": "ACTIVE", "Version": 1,
        "CreatedAt": "2026-08-08T00:00:00+00:00", "CreatedBy": "fixture",
        "UpdatedAt": "2026-08-08T00:00:00+00:00", "UpdatedBy": "fixture", "DeletedAt": None,
    }


def request(client_id, request_id=None, *, operation="CREATE", record=None, expected_version=None):
    return MutationRequest(request_id=request_id or uuid4(), action=f"client.{operation.lower()}",
                           entity_type="Clients", entity_id=client_id, operation=operation,
                           record=record or client_row(str(client_id)), expected_version=expected_version)


def test_mutation_writes_row_audit_sync_and_processed_request_atomically() -> None:
    repo, client_id = TransactionalInMemorySheetsRepository(), uuid4()
    result = repo.apply(request(client_id), now=datetime(2026, 8, 8, tzinfo=UTC))
    assert result.version == 1
    assert repo.list_rows("Clients")[0]["ClientID"] == str(client_id)
    assert len(repo.list_rows("AuditLog")) == 1
    assert repo.list_changes() [0]["Operation"] == "UPSERT"
    assert len(repo.list_rows("ProcessedRequests")) == 1


def test_mutation_continues_authoritative_change_sequence_from_loaded_workbook() -> None:
    workbook = deepcopy(TransactionalInMemorySheetsRepository()._workbook)
    workbook["SyncChanges"]["rows"].append({
        "ChangeSeq": 41, "AudienceKind": "ALL", "AudienceID": "", "EntityType": "Clients",
        "EntityID": str(uuid4()), "Operation": "UPSERT", "RecordVersion": 1, "DetailVersion": 1,
        "PayloadJSON": "{}", "ChangedAt": "2026-08-08T00:00:00+00:00", "RequestID": str(uuid4()),
    })
    repo = TransactionalInMemorySheetsRepository(workbook)
    result = repo.apply(request(uuid4()))
    assert repo.list_changes()[-1]["ChangeSeq"] == 42
    assert result.version == 1


def test_same_request_replays_but_changed_body_is_rejected() -> None:
    repo, client_id, request_id = TransactionalInMemorySheetsRepository(), uuid4(), uuid4()
    first = request(client_id, request_id)
    repo.apply(first)
    replay = repo.apply(first)
    assert replay.replayed is True
    changed = first.model_copy(update={"record": {**first.record, "DisplayName": "Changed"}})
    with pytest.raises(IdempotencyConflict):
        repo.apply(changed)
    assert len(repo.list_rows("AuditLog")) == 1


def test_retry_reconstructed_with_server_metadata_replays() -> None:
    repo, client_id, request_id = TransactionalInMemorySheetsRepository(), uuid4(), uuid4()
    first = request(client_id, request_id)
    repo.apply(first, now=datetime(2026, 8, 8, 10, tzinfo=UTC))
    reconstructed = first.model_copy(update={"record": {**first.record, "CreatedAt": "later", "UpdatedAt": "later"}})
    assert repo.apply(reconstructed, now=datetime(2026, 8, 8, 11, tzinfo=UTC)).replayed is True


def test_update_requires_current_version_and_delete_emits_tombstone_operation() -> None:
    repo, client_id = TransactionalInMemorySheetsRepository(), uuid4()
    repo.apply(request(client_id))
    update = request(client_id, operation="UPDATE", expected_version=1,
                     record={"DisplayName": "Updated"})
    assert repo.apply(update).version == 2
    with pytest.raises(RepositoryVersionConflict):
        repo.apply(request(client_id, operation="UPDATE", expected_version=1, record={"DisplayName": "Stale"}))
    delete = request(client_id, operation="DELETE", expected_version=2, record={})
    repo.apply(delete)
    assert repo.list_changes()[-1]["Operation"] == "DELETE"
    assert repo.list_rows("Clients")[0]["DeletedAt"]
