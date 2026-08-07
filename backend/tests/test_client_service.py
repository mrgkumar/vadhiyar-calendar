from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.entities import ClientCreateInput
from app.models.enums import ContactType, RecordState
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService


def valid_input() -> ClientCreateInput:
    return ClientCreateInput(display_name="Fictional Client", record_state=RecordState.ACTIVE, contacts=[
        {"contact_type": ContactType.PHONE, "contact_value": "98765 43210", "is_primary": True, "whatsapp_enabled": True},
    ])


def test_client_creation_atomically_writes_client_contacts_and_evidence() -> None:
    repo = TransactionalInMemorySheetsRepository()
    result = ClientCreationService(repo).create(valid_input(), request_id=uuid4(), now=datetime(2026, 8, 8, tzinfo=UTC))
    assert repo.list_rows("Clients")[0]["ClientID"] == str(result.client_id)
    assert repo.list_rows("ClientContacts")[0]["ContactValue"] == "+9876543210"
    assert len(repo.list_rows("AuditLog")) == 2
    assert len(repo.list_changes()) == 2


def test_client_creation_retries_replay_without_duplicate_rows() -> None:
    repo, request_id = TransactionalInMemorySheetsRepository(), uuid4()
    service = ClientCreationService(repo)
    first = service.create(valid_input(), request_id=request_id)
    second = service.create(valid_input(), request_id=request_id)
    assert second.replayed is True
    assert second.client_id == first.client_id
    assert len(repo.list_rows("Clients")) == 1
    assert len(repo.list_rows("ClientContacts")) == 1


def test_batch_rolls_back_all_rows_if_a_later_mutation_fails() -> None:
    repo = TransactionalInMemorySheetsRepository()
    # A duplicate contact entity in one batch causes the second create to fail.
    from app.repositories.transactional import MutationRequest
    client_id, contact_id = uuid4(), uuid4()
    base = {"ClientID": str(client_id), "DisplayName": "Fictional", "FamilyName": None, "PreferredLanguage": None,
            "PreferredContactMethod": None, "AddressLine": None, "Locality": None, "City": None, "PostalCode": None,
            "MapsURL": None, "GeneralNotes": None, "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
            "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    request = MutationRequest(request_id=uuid4(), action="fixture.create", entity_type="Clients", entity_id=client_id, operation="CREATE", record=base)
    duplicate = request.model_copy(update={"request_id": uuid4()})
    with pytest.raises(ValueError):
        repo.apply_batch([request, duplicate])
    assert repo.list_rows("Clients") == []
    assert repo.list_rows("AuditLog") == []
