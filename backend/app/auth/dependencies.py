from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, Header, HTTPException, Request

from app.auth.interfaces import InMemoryUserDirectory, UnavailableIdentityVerifier
from app.auth.models import AuthenticatedSession
from app.auth.service import AuthService, AuthenticationError
from app.auth.sessions import SessionManager
from app.config import Settings, get_settings
from app.models.enums import Role


@lru_cache
def get_auth_service(settings: Settings = Depends(get_settings)) -> AuthService:
    return AuthService(UnavailableIdentityVerifier(), InMemoryUserDirectory(), SessionManager(settings.session_secret))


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
) -> str:
    if origin != settings.app_origin:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    if not x_csrf_token:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return x_csrf_token


def require_admin_session(session: AuthenticatedSession = Depends(current_session)) -> AuthenticatedSession:
    if session.user.role is not Role.ADMIN:
        raise HTTPException(status_code=403, detail="FORBIDDEN")
    return session
