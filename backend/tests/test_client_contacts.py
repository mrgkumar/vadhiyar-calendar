from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.auth.models import ApplicationUser
from app.domain.entities import ContactInput
from app.models.enums import ContactType, Role
from app.repositories.transactional import IdempotencyConflict, TransactionalInMemorySheetsRepository
from app.services.clients import ClientContactService, ClientCreationService, ContactValidationError
from app.tests_support import client_create_input


def user() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="fixture@example.test",
                           display_name="Fictional Admin", role=Role.ADMIN)


def test_contact_service_normalizes_and_rejects_duplicate_primary_phone() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = user()
    client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4())
    service = ClientContactService(repo)
    contact = service.create(owner, client.client_id, ContactInput(contact_type=ContactType.PHONE, contact_value="91234 56789", is_primary=False), request_id=uuid4())
    assert repo.get_row("ClientContacts", contact.contact_id)["ContactValue"] == "+9123456789"
    with pytest.raises(ContactValidationError, match="duplicate phone"):
        service.create(owner, client.client_id, ContactInput(contact_type=ContactType.PHONE, contact_value="91234-56789"), request_id=uuid4())
    with pytest.raises(ContactValidationError, match="primary"):
        service.create(owner, client.client_id, ContactInput(contact_type=ContactType.EMAIL, contact_value="fictional@example.test", is_primary=True), request_id=uuid4())


def test_contact_update_checks_version_and_archive_is_tombstone() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4())
    service = ClientContactService(repo)
    contact_id = client.contact_ids[0]
    updated = service.update(owner, client.client_id, contact_id, {"ContactValue": "9999988888"}, expected_version=1, request_id=uuid4())
    assert updated.version == 2
    with pytest.raises(ValueError, match="current version"):
        service.update(owner, client.client_id, contact_id, {"ContactValue": "8888877777"}, expected_version=1, request_id=uuid4())
    service.archive(owner, client.client_id, contact_id, expected_version=2, request_id=uuid4())
    assert repo.get_row("ClientContacts", contact_id)["RecordState"] == "ARCHIVED"


def test_contact_list_is_client_authorized() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4())
    assert len(ClientContactService(repo).list(owner, client.client_id)) == 1
    with pytest.raises(KeyError):
        ClientContactService(repo).list(owner, uuid4())


def test_contact_create_replays_before_duplicate_validation() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4())
    service = ClientContactService(repo)
    request_id = uuid4()
    contact = ContactInput(contact_type=ContactType.EMAIL, contact_value="retry@example.test")
    first = service.create(owner, client.client_id, contact, request_id=request_id)
    replay = service.create(owner, client.client_id, contact, request_id=request_id)
    assert first.contact_id == replay.contact_id and replay.replayed is True
    with pytest.raises(IdempotencyConflict):
        service.create(owner, client.client_id, ContactInput(contact_type=ContactType.EMAIL, contact_value="changed@example.test"), request_id=request_id)


def test_assistant_cannot_mutate_client_contacts() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    client = ClientCreationService(repo).create(client_create_input(), request_id=uuid4())
    assistant = ApplicationUser(user_id=uuid4(), google_subject="contact-assistant", email="contact-assistant@example.test",
                                display_name="Fictional Assistant", role=Role.ASSISTANT)
    with pytest.raises(PermissionError, match="administrators"):
        ClientContactService(repo).create(assistant, client.client_id,
            ContactInput(contact_type=ContactType.EMAIL, contact_value="assistant@example.test"), request_id=uuid4())
