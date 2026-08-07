from __future__ import annotations

import hmac
from fastapi import Depends, Header, HTTPException, Request

from app.auth.interfaces import InMemoryUserDirectory, UnavailableIdentityVerifier
from app.auth.composition import compose_google_auth_service
from app.auth.models import AuthenticatedSession
from app.auth.service import AuthService, AuthenticationError
from app.auth.sessions import SessionManager
from app.config import Settings, get_settings
from app.models.enums import Role


_AUTH_SERVICE_CACHE: dict[tuple[str, str, str, str], AuthService] = {}


def get_auth_service(settings: Settings = Depends(get_settings)) -> AuthService:
    key = (settings.auth_mode, settings.session_secret, settings.google_oauth_client_id, settings.operational_spreadsheet_id)
    service = _AUTH_SERVICE_CACHE.get(key)
    if service is None:
        if settings.auth_mode == "google":
            service = compose_google_auth_service(settings)
        else:
            service = AuthService(UnavailableIdentityVerifier(), InMemoryUserDirectory(), SessionManager(settings.session_secret))
        _AUTH_SERVICE_CACHE[key] = service
    return service


def clear_auth_service_cache() -> None:
    """Clear composed sessions during process/test lifecycle boundaries."""
    _AUTH_SERVICE_CACHE.clear()


def current_session(
    request: Request,
    auth: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedSession:
    try:
        return auth.authenticate(request.cookies.get(settings.session_cookie_name))
    except AuthenticationError as error:
        raise HTTPException(status_code=401, detail=error.args[0]) from error


def require_csrf(
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    origin: str | None = Header(default=None, alias="Origin"),
    settings: Settings = Depends(get_settings),
    session: AuthenticatedSession | None = Depends(current_session),
) -> str:
    if origin != settings.app_origin:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    if not x_csrf_token:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    if isinstance(session, AuthenticatedSession) and not hmac.compare_digest(x_csrf_token, session.claims.csrf_token):
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return x_csrf_token


def require_admin_session(session: AuthenticatedSession = Depends(current_session)) -> AuthenticatedSession:
    if session.user.role is not Role.ADMIN:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return session
