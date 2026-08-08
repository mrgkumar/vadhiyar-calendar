from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.clients import (
    ClientCreateBody, ClientPatchBody, ContactInput, ContactPatchBody, archive_client, archive_client_contact,
    create_client, create_client_contact, create_client_important_date, get_client, list_client_contacts,
    list_client_important_dates, list_clients,
    ImportantDateInput, ImportantDatePatchBody, archive_client_important_date, update_client_important_date,
    update_client, update_client_contact,
)
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.clients import ClientContactService, ClientCreationService, ClientMutationService, ClientReadService, UnavailableClientCreationService
from app.services.important_dates import ImportantDateService


def session(role: Role) -> AuthenticatedSession:
    now = datetime.now(UTC)
    user = ApplicationUser(user_id=uuid4(), google_subject="fixture", email="fixture@example.test",
                           display_name="Fictional User", role=role)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id,
                           google_subject=user.google_subject, role=role, csrf_token="csrf",
                           issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def body() -> ClientCreateBody:
    return ClientCreateBody.model_validate({
        "client": {"displayName": "Fictional Client", "recordState": "ACTIVE"},
        "contacts": [{"contactType": "PHONE", "contactValue": "9876543210", "isPrimary": True, "whatsAppEnabled": True}],
    })


def test_admin_client_api_uses_nested_contract_and_repository_service() -> None:
    result = create_client(body(), idempotency_key=uuid4(), session=session(Role.ADMIN), _csrf_token="csrf",
                           service=ClientCreationService(TransactionalInMemorySheetsRepository()))
    assert result.version == 1
    assert len(result.contact_ids) == 1


def test_unconfigured_client_api_fails_closed() -> None:
    with pytest.raises(HTTPException) as error:
        create_client(body(), idempotency_key=uuid4(), session=session(Role.ADMIN), _csrf_token="csrf",
                      service=UnavailableClientCreationService())
    assert error.value.status_code == 503


def test_assistant_cannot_use_admin_client_creation_seam() -> None:
    from app.auth.dependencies import require_admin_session
    with pytest.raises(HTTPException) as error:
        require_admin_session(session(Role.ASSISTANT))
    assert error.value.status_code == 403


def test_client_body_requires_a_usable_phone_contact() -> None:
    invalid = {"client": {"displayName": "Fictional Client", "recordState": "ACTIVE"},
               "contacts": [{"contactType": "EMAIL", "contactValue": "fictional@example.test", "isPrimary": True, "whatsAppEnabled": False}]}
    with pytest.raises(ValueError, match="phone"):
        ClientCreateBody.model_validate(invalid).to_domain()


def test_client_read_api_uses_authorized_query_service() -> None:
    client_id = uuid4()

    class Repo:
        def list_rows(self, sheet_name: str):
            return {
                "Clients": [{"ClientID": str(client_id), "DisplayName": "Fictional Client", "DeletedAt": ""}],
                "ClientContacts": [], "ClientImportantDates": [], "Events": [], "EventAssignments": [],
            }[sheet_name]

    service = ClientReadService(Repo())
    assert list_clients(session=session(Role.ADMIN), service=service)[0]["ClientID"] == str(client_id)
    assert get_client(client_id=client_id, session=session(Role.ADMIN), service=service).client["DisplayName"] == "Fictional Client"


def test_client_update_and_archive_api_require_admin_mutation_headers() -> None:
    repo = TransactionalInMemorySheetsRepository()
    created = ClientCreationService(repo).create(valid_input_for_api(), request_id=uuid4())
    service = ClientMutationService(repo)
    patch = ClientPatchBody.model_validate({"displayName": "Updated Fictional Client"})
    updated = update_client(client_id=created.client_id, payload=patch, idempotency_key=uuid4(), expected_version=1,
                            session=session(Role.ADMIN), _csrf_token="csrf", service=service)
    assert updated.version == 2
    archive_client(client_id=created.client_id, idempotency_key=uuid4(), expected_version=2,
                   session=session(Role.ADMIN), _csrf_token="csrf", service=service)
    assert repo.get_row("Clients", created.client_id)["RecordState"] == "ARCHIVED"


def valid_input_for_api():
    return ClientCreateBody.model_validate({
        "client": {"displayName": "Fictional Client", "recordState": "ACTIVE"},
        "contacts": [{"contactType": "PHONE", "contactValue": "9876543210", "isPrimary": True, "whatsAppEnabled": True}],
    }).to_domain()


def test_nested_contact_api_supports_read_create_update_and_archive() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = session(Role.ADMIN)
    created = ClientCreationService(repo).create(valid_input_for_api(), request_id=uuid4())
    service = ClientContactService(repo)
    assert len(list_client_contacts(client_id=created.client_id, session=owner, service=service)) == 1
    new_contact = create_client_contact(
        client_id=created.client_id,
        payload=ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "fictional@example.test", "isPrimary": False, "whatsAppEnabled": False}),
        idempotency_key=uuid4(), session=owner, _csrf_token="csrf", service=service,
    )
    updated = update_client_contact(
        client_id=created.client_id, contact_id=new_contact.contact_id,
        payload=ContactPatchBody.model_validate({"label": "Email"}),
        idempotency_key=uuid4(), expected_version=1, session=owner, _csrf_token="csrf", service=service,
    )
    assert updated.version == 2
    archive_client_contact(client_id=created.client_id, contact_id=new_contact.contact_id,
                           idempotency_key=uuid4(), expected_version=2, session=owner,
                           _csrf_token="csrf", service=service)


def test_important_date_api_supports_gregorian_list_and_create() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = session(Role.ADMIN)
    created = ClientCreationService(repo).create(valid_input_for_api(), request_id=uuid4())
    service = ImportantDateService(repo)
    result = create_client_important_date(
        client_id=created.client_id,
        payload=ImportantDateInput.model_validate({"label": "Fictional anniversary", "dateMode": "GREGORIAN_ANNUAL", "gregorianMonth": 2, "gregorianDay": 28}),
        idempotency_key=uuid4(), session=owner, _csrf_token="csrf", service=service,
    )
    assert result.version == 1
    assert list_client_important_dates(client_id=created.client_id, session=owner, service=service)[0]["Label"] == "Fictional anniversary"


def test_important_date_update_and_archive_are_scoped_and_versioned() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = session(Role.ADMIN)
    created = ClientCreationService(repo).create(valid_input_for_api(), request_id=uuid4())
    service = ImportantDateService(repo)
    date = create_client_important_date(
        client_id=created.client_id,
        payload=ImportantDateInput.model_validate({"label": "Fictional anniversary", "dateMode": "GREGORIAN_ANNUAL", "gregorianMonth": 2, "gregorianDay": 28}),
        idempotency_key=uuid4(), session=owner, _csrf_token="csrf", service=service,
    )
    updated = update_client_important_date(
        client_id=created.client_id, important_date_id=date.important_date_id,
        payload=ImportantDatePatchBody.model_validate({"label": "Updated fictional anniversary", "gregorianMonth": 3, "gregorianDay": 15}),
        idempotency_key=uuid4(), expected_version=1, session=owner, _csrf_token="csrf", service=service,
    )
    assert updated.version == 2
    assert repo.get_row("ClientImportantDates", date.important_date_id)["Label"] == "Updated fictional anniversary"
    archive_client_important_date(client_id=created.client_id, important_date_id=date.important_date_id,
                                  idempotency_key=uuid4(), expected_version=2, session=owner,
                                  _csrf_token="csrf", service=service)
    assert repo.get_row("ClientImportantDates", date.important_date_id)["DeletedAt"] is not None
