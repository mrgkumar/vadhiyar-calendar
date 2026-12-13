from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.domain.entities import ClientCreateInput
from app.auth.models import ApplicationUser
from app.models.enums import ContactType, RecordState, Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientCreationService, ClientMutationService


def valid_input() -> ClientCreateInput:
    return ClientCreateInput(display_name="Fictional Client", record_state=RecordState.ACTIVE, contacts=[
        {"contact_type": ContactType.PHONE, "contact_value": "98765 43210", "is_primary": True, "whatsapp_enabled": True},
    ])


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def assistant() -> ApplicationUser:
    return admin().model_copy(update={"role": Role.ASSISTANT})


def test_client_creation_atomically_writes_client_contacts_and_evidence() -> None:
    repo = TransactionalInMemorySheetsRepository()
    result = ClientCreationService(repo).create(valid_input(), request_id=uuid4(), now=datetime(2026, 8, 8, tzinfo=UTC))
    assert repo.list_rows("Clients")[0]["ClientID"] == str(result.client_id)
    assert repo.list_rows("ClientContacts")[0]["ContactValue"] == "+9876543210"
    assert len(repo.list_rows("AuditLog")) == 2
    assert len(repo.list_changes()) == 2


def test_client_creation_persists_structured_ritual_profile_without_horoscope_defaults() -> None:
    input_data = ClientCreateInput.model_validate({**valid_input().model_dump(), "panchangamRitualProfile": {"familyTradition": "TAMIL"}})
    repo = TransactionalInMemorySheetsRepository()

    result = ClientCreationService(repo).create(input_data, request_id=uuid4())

    row = repo.get_row("Clients", result.client_id)
    assert row["PanchangamRitualProfileJSON"] == '{"familyTradition": "TAMIL", "requiresLineageDetails": false}'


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
            "MapsURL": None, "GeneralNotes": None, "PanchangamRitualProfileJSON": "{}", "RecordState": "ACTIVE", "Version": 1, "CreatedAt": "", "CreatedBy": "fixture",
            "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None}
    request = MutationRequest(request_id=uuid4(), action="fixture.create", entity_type="Clients", entity_id=client_id, operation="CREATE", record=base)
    duplicate = request.model_copy(update={"request_id": uuid4()})
    with pytest.raises(ValueError):
        repo.apply_batch([request, duplicate])
    assert repo.list_rows("Clients") == []
    assert repo.list_rows("AuditLog") == []


def test_client_update_requires_current_version_and_replays_idempotently() -> None:
    repo, request_id = TransactionalInMemorySheetsRepository(), uuid4()
    creation = ClientCreationService(repo).create(valid_input(), request_id=request_id)
    service = ClientMutationService(repo)
    owner = admin()
    update_request = uuid4()
    updated = service.update(owner, creation.client_id, {"DisplayName": "Updated Fictional Client"}, expected_version=1,
                             request_id=update_request)
    assert updated.version == 2
    replay = service.update(owner, creation.client_id, {"DisplayName": "Updated Fictional Client"}, expected_version=1,
                            request_id=update_request)
    assert replay.replayed is True
    with pytest.raises(ValueError, match="current version"):
        service.update(owner, creation.client_id, {"DisplayName": "Stale"}, expected_version=1, request_id=uuid4())


def test_client_archive_is_a_tombstone_and_is_not_readable() -> None:
    repo = TransactionalInMemorySheetsRepository()
    creation = ClientCreationService(repo).create(valid_input(), request_id=uuid4())
    result = ClientMutationService(repo).archive(admin(), creation.client_id, expected_version=1, request_id=uuid4())
    assert result.version == 2
    archived = repo.get_row("Clients", creation.client_id)
    assert archived is not None and archived["RecordState"] == "ARCHIVED" and archived["DeletedAt"]


def test_client_update_and_archive_are_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    creation = ClientCreationService(repo).create(valid_input(), request_id=uuid4())
    service = ClientMutationService(repo)
    with pytest.raises(PermissionError, match="administrators"):
        service.update(assistant(), creation.client_id, {"DisplayName": "Blocked"}, expected_version=1, request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.archive(assistant(), creation.client_id, expected_version=1, request_id=uuid4())


def test_client_creation_for_user_is_admin_only_while_system_import_remains_separate() -> None:
    repo = TransactionalInMemorySheetsRepository()
    service = ClientCreationService(repo)
    with pytest.raises(PermissionError, match="administrators"):
        service.create_for_user(assistant(), valid_input(), request_id=uuid4())
    owner = admin()
    created = service.create_for_user(owner, valid_input(), request_id=uuid4())
    assert repo.get_row("Clients", created.client_id)["CreatedBy"] == str(owner.user_id)
