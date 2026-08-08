from uuid import uuid4

import pytest
from fastapi import HTTPException, Response
from starlette.requests import Request

from app.api.auth import CredentialInput, exchange, logout, me
from app.auth.dependencies import current_session, require_admin_session, require_csrf
from app.auth.interfaces import IdentityVerificationError, InMemoryUserDirectory
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims, VerifiedGoogleIdentity
from app.auth.service import AuthService
from app.auth.sessions import SessionManager
from app.auth.sheets_users import SheetsUserDirectory
from app.models.enums import Role
from app.config import Settings


class BoundaryVerifier:
    def verify(self, credential: str) -> VerifiedGoogleIdentity:
        if credential != "fictional-id-token":
            raise IdentityVerificationError("invalid token")
        return VerifiedGoogleIdentity(
            subject="fictional-google-subject",
            email="fictional.admin@example.test",
            display_name="Fictional Admin",
        )


def make_user(role: Role = Role.ADMIN, active: bool = True) -> ApplicationUser:
    return ApplicationUser(
        user_id=uuid4(), google_subject="fictional-google-subject",
        email="fictional.admin@example.test", display_name="Fictional Admin",
        role=role, active=active,
    )


def make_auth(user: ApplicationUser | None = None) -> AuthService:
    user = user or make_user()
    return AuthService(
        BoundaryVerifier(), InMemoryUserDirectory([user]),
        SessionManager("fictional-session-secret-long-enough"),
    )


def request_with_cookie(cookie: str, origin: str | None = None) -> Request:
    headers = [(b"cookie", f"vadhiyar_session={cookie}".encode())]
    if origin:
        headers.append((b"origin", origin.encode()))
    return Request({"type": "http", "method": "POST", "path": "/auth/logout", "headers": headers})


def test_exchange_sets_http_only_session_and_readable_csrf_cookie() -> None:
    auth = make_auth()
    response = Response()
    settings = Settings(
        google_oauth_client_id="fictional-client-id", operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar", panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-settings-secret-long-enough",
    )

    result = exchange(CredentialInput(credential="fictional-id-token"), response, auth, settings)

    assert result.role == Role.ADMIN.value
    assert result.google_subject == "fictional-google-subject"
    set_cookies = [value.decode() for key, value in response.raw_headers if key == b"set-cookie"]
    assert any("vadhiyar_session=" in value and "HttpOnly" in value for value in set_cookies)
    assert any("vadhiyar_csrf=" in value and "HttpOnly" not in value for value in set_cookies)
    assert all("SameSite=lax" in value for value in set_cookies)


def test_exchange_honors_configured_cookie_samesite_policy() -> None:
    auth = make_auth()
    response = Response()
    settings = Settings(
        google_oauth_client_id="fictional-client-id", operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar", panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-settings-secret-long-enough", session_cookie_samesite="strict",
    )

    exchange(CredentialInput(credential="fictional-id-token"), response, auth, settings)

    set_cookies = [value.decode() for key, value in response.raw_headers if key == b"set-cookie"]
    assert all("SameSite=strict" in value for value in set_cookies)


def test_session_dependency_resolves_cookie_and_me_returns_authorized_user() -> None:
    auth = make_auth()
    token, session = auth.exchange("fictional-id-token")
    settings = Settings(
        google_oauth_client_id="fictional-client-id", operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar", panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-settings-secret-long-enough",
    )
    resolved = current_session(request_with_cookie(token), auth, settings)

    assert resolved.claims.session_id == session.claims.session_id
    assert me(resolved).email == "fictional.admin@example.test"


def test_logout_requires_same_origin_and_session_csrf_then_revokes_cookie_session() -> None:
    auth = make_auth()
    token, session = auth.exchange("fictional-id-token")
    settings = Settings(
        google_oauth_client_id="fictional-client-id", operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar", panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-settings-secret-long-enough",
    )
    with pytest.raises(HTTPException, match="403"):
        require_csrf(session.claims.csrf_token, "https://wrong.example", settings)
    with pytest.raises(HTTPException, match="403"):
        logout(Response(), session, "wrong-csrf", auth, settings)

    response = Response()
    assert logout(response, session, session.claims.csrf_token, auth, settings) is None
    with pytest.raises(Exception, match="AUTH_REQUIRED"):
        auth.authenticate(token)
    assert any(b"vadhiyar_session=" in value for key, value in response.raw_headers if key == b"set-cookie")


def test_mutation_csrf_dependency_compares_header_to_session_token() -> None:
    auth = make_auth()
    _, session = auth.exchange("fictional-id-token")
    settings = Settings(
        google_oauth_client_id="fictional-client-id", operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar", panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="fictional-settings-secret-long-enough",
    )
    with pytest.raises(HTTPException, match="403"):
        require_csrf("wrong-csrf", settings.app_origin, settings, session)
    assert require_csrf(session.claims.csrf_token, settings.app_origin, settings, session) == session.claims.csrf_token


def test_admin_dependency_rejects_assistant_even_with_valid_session() -> None:
    assistant = make_user(Role.ASSISTANT)
    auth = make_auth(assistant)
    _, session = auth.exchange("fictional-id-token")

    with pytest.raises(HTTPException) as error:
        require_admin_session(session)
    assert error.value.status_code == 403


def test_users_sheet_directory_is_active_and_fail_closed_on_invalid_rows() -> None:
    user_id = uuid4()

    class FakeUsersRepository:
        def list_rows(self, sheet_name: str) -> list[dict[str, object]]:
            assert sheet_name == "Users"
            return [
                {"UserID": str(user_id), "GoogleSubject": "disabled", "Email": "x@example.test", "DisplayName": "X", "Role": "ADMIN", "Active": "FALSE"},
                {"UserID": "not-a-uuid", "GoogleSubject": "fictional-google-subject", "Email": "x@example.test", "DisplayName": "X", "Role": "ADMIN", "Active": "TRUE"},
                {"UserID": str(user_id), "GoogleSubject": "fictional-google-subject", "Email": "admin@example.test", "DisplayName": "Fictional Admin", "Role": "ADMIN", "Active": "TRUE", "AuthorizationVersion": "3"},
            ]

    resolved = SheetsUserDirectory(FakeUsersRepository()).find_active_by_subject("fictional-google-subject")
    assert resolved is not None
    assert resolved.authorization_version == 3
    assert SheetsUserDirectory(FakeUsersRepository()).find_active_by_subject("disabled") is None
