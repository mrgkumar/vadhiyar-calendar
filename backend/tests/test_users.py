from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.api.users import UserAccessInput, UserAccessPatch, create_user, list_users, update_user
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.users import UserAccessCreate, UserAccessService, UserAccessConflict


def admin() -> ApplicationUser:
    return ApplicationUser(user_id=uuid4(), google_subject="admin", email="admin@example.test", display_name="Fictional Admin", role=Role.ADMIN)


def session(user: ApplicationUser) -> AuthenticatedSession:
    now = datetime.now(UTC)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id, google_subject=user.google_subject,
                             role=user.role, csrf_token="csrf", issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def test_user_access_create_update_increments_authorization_version_and_replays() -> None:
    repo, actor = TransactionalInMemorySheetsRepository(), admin()
    service = UserAccessService(repo)
    created = service.create(actor, UserAccessCreate(google_subject="assistant-sub", email="assistant@example.test", display_name="Fictional Assistant", role=Role.ASSISTANT, active=True), request_id=uuid4())
    assert created.authorization_version == 1
    request_id = uuid4()
    updated = service.update(actor, created.user_id, {"Active": False}, expected_version=1, request_id=request_id)
    assert updated.version == 2 and updated.authorization_version == 2
    replay = service.update(actor, created.user_id, {"Active": False}, expected_version=1, request_id=request_id)
    assert replay.replayed is True


def test_user_access_mutations_are_admin_only_at_service_boundary() -> None:
    repo = TransactionalInMemorySheetsRepository()
    service = UserAccessService(repo)
    assistant = admin().model_copy(update={"role": Role.ASSISTANT})
    data = UserAccessCreate(google_subject="blocked-sub", email="blocked@example.test", display_name="Blocked", role=Role.ASSISTANT, active=True)
    with pytest.raises(PermissionError, match="administrators"):
        service.create(assistant, data, request_id=uuid4())

    created = service.create(admin(), data, request_id=uuid4())
    with pytest.raises(PermissionError, match="administrators"):
        service.update(assistant, created.user_id, {"Active": False}, expected_version=1, request_id=uuid4())


def test_duplicate_google_subject_is_rejected() -> None:
    repo, actor = TransactionalInMemorySheetsRepository(), admin()
    service = UserAccessService(repo)
    service.create(actor, UserAccessCreate(google_subject="duplicate", email="one@example.test", display_name="One", role=Role.ADMIN, active=True), request_id=uuid4())
    with pytest.raises(UserAccessConflict, match="already authorized"):
        service.create(actor, UserAccessCreate(google_subject="duplicate", email="two@example.test", display_name="Two", role=Role.ASSISTANT, active=True), request_id=uuid4())


def test_user_api_routes_are_admin_control_plane() -> None:
    repo, actor = TransactionalInMemorySheetsRepository(), admin()
    service = UserAccessService(repo)
    created = create_user(UserAccessInput.model_validate({"googleSubject": "assistant-sub", "email": "assistant@example.test", "displayName": "Assistant", "role": "ASSISTANT", "active": True}), uuid4(), session(actor), "csrf", service)
    assert list_users(session(actor), service)[0]["GoogleSubject"] == "assistant-sub"
    updated = update_user(created.user_id, UserAccessPatch.model_validate({"active": False}), uuid4(), 1, session(actor), "csrf", service)
    assert updated.authorization_version == 2


def test_user_create_replays_before_google_subject_uniqueness_validation() -> None:
    repo, actor = TransactionalInMemorySheetsRepository(), admin()
    service = UserAccessService(repo)
    request_id = uuid4()
    data = UserAccessCreate(google_subject="retry-sub", email="retry@example.test", display_name="Retry User", role=Role.ASSISTANT, active=True)
    first = service.create(actor, data, request_id=request_id)
    replay = service.create(actor, data, request_id=request_id)
    assert replay.user_id == first.user_id and replay.replayed is True
