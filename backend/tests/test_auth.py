from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.auth.interfaces import IdentityVerificationError, InMemoryUserDirectory
from app.auth.models import ApplicationUser, VerifiedGoogleIdentity
from app.auth.service import AuthService, AuthenticationError
from app.auth.sessions import SessionError, SessionManager
from app.models.enums import Role


class FakeVerifier:
    def __init__(self, identity: VerifiedGoogleIdentity | None = None) -> None:
        self.identity = identity

    def verify(self, credential: str) -> VerifiedGoogleIdentity:
        if credential != "valid-credential" or self.identity is None:
            raise IdentityVerificationError("invalid")
        return self.identity


def make_service(active: bool = True) -> AuthService:
    identity = VerifiedGoogleIdentity(subject="google-sub", email="admin@example.test", display_name="Admin")
    user = ApplicationUser(user_id=uuid4(), google_subject=identity.subject, email=identity.email, display_name=identity.display_name, role=Role.ADMIN, active=active)
    return AuthService(FakeVerifier(identity), InMemoryUserDirectory([user]), SessionManager("a-development-secret-long-enough"))


def test_exchange_creates_signed_session_and_csrf_token() -> None:
    service = make_service()
    token, created = service.exchange("valid-credential")
    authenticated = service.authenticate(token)
    assert authenticated.user.email == "admin@example.test"
    assert created.claims.csrf_token
    service.sessions.verify_csrf(authenticated, created.claims.csrf_token)


def test_invalid_credential_and_inactive_user_fail_closed() -> None:
    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        make_service().exchange("bad")
    with pytest.raises(AuthenticationError, match="FORBIDDEN"):
        make_service(active=False).exchange("valid-credential")


def test_forged_or_revoked_session_and_bad_csrf_are_rejected() -> None:
    service = make_service()
    token, session = service.exchange("valid-credential")
    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        service.authenticate(token + "forged")
    with pytest.raises(AuthenticationError, match="FORBIDDEN"):
        service.logout(session, "wrong-csrf")
    service.logout(session, session.claims.csrf_token)
    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        service.authenticate(token)


def test_existing_session_is_revoked_when_authorization_directory_changes() -> None:
    identity = VerifiedGoogleIdentity(subject="google-sub", email="admin@example.test", display_name="Admin")
    user = ApplicationUser(user_id=uuid4(), google_subject=identity.subject, email=identity.email,
                           display_name=identity.display_name, role=Role.ADMIN, authorization_version=1)
    directory = InMemoryUserDirectory([user])
    service = AuthService(FakeVerifier(identity), directory, SessionManager("a-development-secret-long-enough"))
    token, session = service.exchange("valid-credential")
    directory.users[identity.subject] = user.model_copy(update={"role": Role.ASSISTANT, "authorization_version": 2})

    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        service.authenticate(token)
    with pytest.raises(AuthenticationError, match="AUTH_REQUIRED"):
        service.authenticate(token)
    assert session.claims.session_id not in service.sessions._sessions


def test_expired_session_is_rejected() -> None:
    manager = SessionManager("a-development-secret-long-enough", lifetime=timedelta(seconds=-1))
    identity = VerifiedGoogleIdentity(subject="subject", email="user@example.test", display_name="User")
    user = ApplicationUser(user_id=uuid4(), google_subject=identity.subject, email=identity.email, display_name="User", role=Role.ASSISTANT)
    token, _ = manager.create(user)
    with pytest.raises(SessionError, match="expired"):
        manager.read(token)
