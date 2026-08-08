from uuid import uuid4

import pytest

from app.api.colleagues import (
    ColleagueInput, ColleaguePatch, archive_colleague_contact, create_colleague,
    create_colleague_contact, get_colleague, list_colleagues, update_colleague_contact,
)
from app.auth.models import ApplicationUser
from app.models.enums import ContactType, Role
from app.repositories.transactional import IdempotencyConflict, TransactionalInMemorySheetsRepository
from app.services.colleagues import ColleagueContactService, ColleagueCreate, ColleagueMutationService, ColleagueReadService
from app.api.clients import ContactInput, ContactPatchBody


def user(role: Role = Role.ADMIN) -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="fixture", email="fixture@example.test", display_name="Fictional User", role=role)


def test_colleague_crud_projection_and_contact_management() -> None:
    repo = TransactionalInMemorySheetsRepository()
    admin = user()
    created = ColleagueMutationService(repo).create(admin, ColleagueCreate(display_name="Fictional Purohit", notes="admin note", record_state="ACTIVE"), request_id=uuid4())
    reader = ColleagueReadService(repo)
    assert reader.get(admin, created.colleague_id).colleague["Notes"] == "admin note"
    assistant = user(Role.ASSISTANT).model_copy(update={"colleague_id": created.colleague_id})
    assert "Notes" not in reader.get(assistant, created.colleague_id).colleague
    updated = ColleagueMutationService(repo).update(admin, created.colleague_id, {"Area": "Fictional Area"}, expected_version=1, request_id=uuid4())
    assert updated.version == 2
    contacts = ColleagueContactService(repo)
    contact = contacts.create(admin, created.colleague_id, ContactInput.model_validate({"contactType": "PHONE", "contactValue": "98765 43210", "isPrimary": True, "whatsAppEnabled": True}).to_domain(), request_id=uuid4())
    assert repo.get_row("ColleagueContacts", contact.contact_id)["ContactValue"] == "+9876543210"
    with pytest.raises(ValueError, match="duplicate"):
        contacts.create(admin, created.colleague_id, ContactInput.model_validate({"contactType": "PHONE", "contactValue": "9876543210", "isPrimary": False, "whatsAppEnabled": False}).to_domain(), request_id=uuid4())


def test_assistant_colleague_reads_are_limited_to_linked_colleague() -> None:
    repo = TransactionalInMemorySheetsRepository()
    admin = user()
    own = ColleagueMutationService(repo).create(
        admin, ColleagueCreate(display_name="Own Fictional Purohit", record_state="ACTIVE"), request_id=uuid4()
    )
    other = ColleagueMutationService(repo).create(
        admin, ColleagueCreate(display_name="Other Fictional Purohit", record_state="ACTIVE"), request_id=uuid4()
    )
    assistant = user(Role.ASSISTANT).model_copy(update={"colleague_id": own.colleague_id})
    reader = ColleagueReadService(repo)
    assert [row["ColleagueID"] for row in reader.list(assistant)] == [str(own.colleague_id)]
    assert reader.get(assistant, other.colleague_id) is None

    contacts = ColleagueContactService(repo)
    with pytest.raises(KeyError):
        contacts.list(assistant, other.colleague_id)


def test_colleague_mutations_are_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    admin = user()
    assistant = user(Role.ASSISTANT)
    colleague_service = ColleagueMutationService(repo)
    with pytest.raises(PermissionError, match="administrators"):
        colleague_service.create(assistant, ColleagueCreate(display_name="Blocked", record_state="ACTIVE"), request_id=uuid4())

    colleague = colleague_service.create(admin, ColleagueCreate(display_name="Managed", record_state="ACTIVE"), request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        colleague_service.update(assistant, colleague.colleague_id, {"Area": "Blocked"}, expected_version=1, request_id=uuid4())

    contact_service = ColleagueContactService(repo)
    contact = ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "managed@example.test", "isPrimary": True, "whatsAppEnabled": False}).to_domain()
    with pytest.raises(PermissionError, match="administrators"):
        contact_service.create(assistant, colleague.colleague_id, contact, request_id=uuid4())


def test_colleague_api_contract_routes_use_services() -> None:
    repo = TransactionalInMemorySheetsRepository()
    admin = user()
    service = ColleagueMutationService(repo)
    created = create_colleague(ColleagueInput.model_validate({"displayName": "Fictional Purohit", "recordState": "ACTIVE"}),
                               idempotency_key=uuid4(), session=admin_session(admin), _csrf_token="csrf", service=service)
    read_service = ColleagueReadService(repo)
    assert list_colleagues(session=admin_session(admin), service=read_service)[0]["DisplayName"] == "Fictional Purohit"
    assert get_colleague(colleague_id=created.colleague_id, session=admin_session(admin), service=read_service).colleague["DisplayName"] == "Fictional Purohit"
    contact_service = ColleagueContactService(repo)
    result = create_colleague_contact(created.colleague_id, ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "fictional@example.test", "isPrimary": False, "whatsAppEnabled": False}), uuid4(), admin_session(admin), "csrf", contact_service)
    assert result.version == 1


def test_colleague_contact_create_replays_before_duplicate_validation() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = user()
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Retry Purohit", record_state="ACTIVE"), request_id=uuid4())
    service = ColleagueContactService(repo)
    request_id = uuid4()
    contact = ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "retry@example.test", "isPrimary": False, "whatsAppEnabled": False}).to_domain()
    first = service.create(owner, colleague.colleague_id, contact, request_id=request_id)
    replay = service.create(owner, colleague.colleague_id, contact, request_id=request_id)
    assert first.contact_id == replay.contact_id and replay.replayed is True
    with pytest.raises(IdempotencyConflict):
        service.create(owner, colleague.colleague_id, ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "changed@example.test", "isPrimary": False, "whatsAppEnabled": False}).to_domain(), request_id=request_id)


def test_colleague_contact_update_and_archive_are_scoped_and_versioned() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = user()
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="Contact lifecycle", record_state="ACTIVE"), request_id=uuid4())
    service = ColleagueContactService(repo)
    contact = service.create(owner, colleague.colleague_id, ContactInput.model_validate({"contactType": "PHONE", "contactValue": "9876543210", "isPrimary": True, "whatsAppEnabled": True}).to_domain(), request_id=uuid4())
    updated = service.update(owner, colleague.colleague_id, contact.contact_id, {"ContactValue": "9876543211", "WhatsAppEnabled": False}, expected_version=1, request_id=uuid4())
    assert updated.version == 2
    assert repo.get_row("ColleagueContacts", contact.contact_id)["NormalizedValue"] == "+9876543211"
    archived = service.archive(owner, colleague.colleague_id, contact.contact_id, expected_version=2, request_id=uuid4())
    assert archived.version == 3
    assert repo.get_row("ColleagueContacts", contact.contact_id)["DeletedAt"] is not None


def test_colleague_contact_api_update_and_archive_routes() -> None:
    repo = TransactionalInMemorySheetsRepository()
    owner = user()
    colleague = ColleagueMutationService(repo).create(owner, ColleagueCreate(display_name="API contact lifecycle", record_state="ACTIVE"), request_id=uuid4())
    contact = ColleagueContactService(repo).create(owner, colleague.colleague_id, ContactInput.model_validate({"contactType": "EMAIL", "contactValue": "before@example.test", "isPrimary": False, "whatsAppEnabled": False}).to_domain(), request_id=uuid4())
    patched = update_colleague_contact(
        colleague.colleague_id, contact.contact_id,
        ContactPatchBody.model_validate({"contactValue": "after@example.test"}),
        uuid4(), 1, admin_session(owner), "csrf", ColleagueContactService(repo),
    )
    assert patched.version == 2
    archive_colleague_contact(colleague.colleague_id, contact.contact_id, uuid4(), 2, admin_session(owner), "csrf", ColleagueContactService(repo))
    assert repo.get_row("ColleagueContacts", contact.contact_id)["DeletedAt"] is not None


def admin_session(admin: ApplicationUser):
    from datetime import UTC, datetime, timedelta
    from app.auth.models import AuthenticatedSession, SessionClaims
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=admin.user_id, google_subject=admin.google_subject,
                             role=admin.role, csrf_token="csrf", issued_at=now, expires_at=now + timedelta(hours=1)), user=admin)
