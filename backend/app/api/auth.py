from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict

from app.auth.dependencies import current_session, get_auth_service, require_csrf
from app.auth.models import AuthenticatedSession, ApplicationUser
from app.auth.service import AuthService, AuthenticationError
from app.config import Settings, get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


class CredentialInput(BaseModel):
    credential: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    google_subject: str
    email: str
    display_name: str
    role: str
    colleague_id: str | None
    authorization_version: int

    @classmethod
    def from_user(cls, user: ApplicationUser) -> "UserResponse":
        return cls(
            user_id=str(user.user_id), google_subject=user.google_subject, email=user.email, display_name=user.display_name,
            role=user.role.value, colleague_id=str(user.colleague_id) if user.colleague_id else None,
            authorization_version=user.authorization_version,
        )


def _set_session_cookies(response: Response, session: AuthenticatedSession, token: str, settings: Settings) -> None:
    response.set_cookie(settings.session_cookie_name, token, httponly=True, secure=settings.session_cookie_secure, samesite=settings.session_cookie_samesite, max_age=8 * 60 * 60)
    response.set_cookie("vadhiyar_csrf", session.claims.csrf_token, httponly=False, secure=settings.session_cookie_secure, samesite=settings.session_cookie_samesite, max_age=8 * 60 * 60)


@router.post("/exchange", operation_id="exchangeGoogleCredential", response_model=UserResponse)
def exchange(payload: CredentialInput, response: Response, auth: AuthService = Depends(get_auth_service), settings: Settings = Depends(get_settings)) -> UserResponse:
    try:
        token, session = auth.exchange(payload.credential)
    except AuthenticationError as error:
        status = 403 if error.args[0] == "FORBIDDEN" else 401
        raise HTTPException(status_code=status, detail=error.args[0]) from error
    _set_session_cookies(response, session, token, settings)
    return UserResponse.from_user(session.user)


@router.get("/me", operation_id="getCurrentUser", response_model=UserResponse)
def me(session: AuthenticatedSession = Depends(current_session)) -> UserResponse:
    return UserResponse.from_user(session.user)


@router.post("/logout", operation_id="logout", status_code=204)
def logout(
    response: Response,
    session: AuthenticatedSession = Depends(current_session),
    csrf_token: str = Depends(require_csrf),
    auth: AuthService = Depends(get_auth_service),
    settings: Settings = Depends(get_settings),
) -> None:
    try:
        auth.logout(session, csrf_token)
    except AuthenticationError as error:
        raise HTTPException(status_code=403, detail=error.args[0]) from error
    response.delete_cookie(settings.session_cookie_name)
    response.delete_cookie("vadhiyar_csrf")
