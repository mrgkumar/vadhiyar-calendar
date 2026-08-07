from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.api.sync import bootstrap, get_sync_service, sync
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.main import app
from app.models.enums import Role
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.services.sync import AuthorizedSyncService, SyncIntegrationUnavailable, UnavailableSyncService


def session() -> AuthenticatedSession:
    now = datetime.now(UTC)
    user = ApplicationUser(user_id=uuid4(), google_subject="fixture-admin", email="fixture@example.test",
                           display_name="Fictional Admin", role=Role.ADMIN)
    return AuthenticatedSession(claims=SessionClaims(session_id="fixture", user_id=user.user_id,
                           google_subject=user.google_subject, role=user.role, csrf_token="csrf",
                           issued_at=now, expires_at=now + timedelta(hours=1)), user=user)


def test_sync_route_functions_use_injected_repository_and_openapi_paths_exist() -> None:
    result = bootstrap(session(), AuthorizedSyncService(TransactionalInMemorySheetsRepository()))
    assert result.dataset_generation == "fixture-1"
    page = sync(cursor=0, limit=1, session=session(),
                service=AuthorizedSyncService(TransactionalInMemorySheetsRepository()))
    assert page.changes == []
    assert "/api/v1/bootstrap" in app.openapi()["paths"]
    assert "/api/v1/sync" in app.openapi()["paths"]


def test_sync_default_is_fail_closed() -> None:
    service = get_sync_service()
    assert isinstance(service, UnavailableSyncService)
    with pytest.raises(SyncIntegrationUnavailable):
        service.bootstrap(session())
