from uuid import uuid4

import pytest

from app.api.event_types import EventTypeInput, EventTypePatch, create_event_type, list_event_types, update_event_type
from datetime import UTC, datetime, timedelta

from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.event_types import EventTypeCreate, EventTypeService


def user(role: Role = Role.ADMIN) -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="fixture", email="fixture@example.test", display_name="Fictional User", role=role)


def admin_session(owner: ApplicationUser) -> AuthenticatedSession:
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=owner.user_id,
                             google_subject=owner.google_subject, role=owner.role, csrf_token="csrf",
                             issued_at=now, expires_at=now + timedelta(hours=1)), user=owner)


def test_event_type_create_list_update_uses_contract_fields_and_versions() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    service = EventTypeService(repo)
    created = service.create(owner, EventTypeCreate(name="Fictional Homam", default_duration_minutes=90, record_state="ACTIVE"), request_id=uuid4())
    assert service.list()[0]["Name"] == "Fictional Homam"
    updated = service.update(owner, created.event_type_id, {"DefaultDurationMinutes": 120}, expected_version=1, request_id=uuid4())
    assert updated.version == 2


def test_event_type_api_routes_use_admin_service() -> None:
    repo, owner = TransactionalInMemorySheetsRepository(), user()
    service = EventTypeService(repo)
    created = create_event_type(EventTypeInput.model_validate({"name": "Fictional Homam", "recordState": "ACTIVE"}),
                                uuid4(), admin_session(owner), "csrf", service)
    assert list_event_types(admin_session(owner), service)[0]["Name"] == "Fictional Homam"
    updated = update_event_type(created.event_type_id, EventTypePatch.model_validate({"name": "Updated Fictional Homam"}),
                                 uuid4(), 1, admin_session(owner), "csrf", service)
    assert updated.version == 2


def test_event_type_mutations_are_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    service = EventTypeService(repo)
    assistant = user(Role.ASSISTANT)
    with pytest.raises(PermissionError, match="administrators"):
        service.create(assistant, EventTypeCreate(name="Blocked", record_state="ACTIVE"), request_id=uuid4())

    admin = user()
    created = service.create(admin, EventTypeCreate(name="Managed", record_state="ACTIVE"), request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.update(assistant, created.event_type_id, {"Name": "Blocked"}, expected_version=1, request_id=uuid4())
