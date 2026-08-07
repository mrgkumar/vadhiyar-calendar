from __future__ import annotations

from app.auth.interfaces import IdentityVerificationError, IdentityVerifier, UserDirectory
from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims
from app.auth.sessions import SessionError, SessionManager


class AuthenticationError(ValueError):
    pass


class AuthService:
    def __init__(self, verifier: IdentityVerifier, users: UserDirectory, sessions: SessionManager) -> None:
        self.verifier = verifier
        self.users = users
        self.sessions = sessions

    def exchange(self, credential: str) -> tuple[str, AuthenticatedSession]:
        try:
            identity = self.verifier.verify(credential)
        except IdentityVerificationError as error:
            raise AuthenticationError("AUTH_REQUIRED") from error
        user = self.users.find_active_by_subject(identity.subject)
        if user is None:
            raise AuthenticationError("FORBIDDEN")
        return self.sessions.create(user)

    def authenticate(self, token: str | None) -> AuthenticatedSession:
        if not token:
            raise AuthenticationError("AUTH_REQUIRED")
        try:
            return self.sessions.read(token)
        except SessionError as error:
            raise AuthenticationError("AUTH_REQUIRED") from error

    def logout(self, session: AuthenticatedSession, csrf_token: str | None) -> None:
        try:
            self.sessions.verify_csrf(session, csrf_token)
        except SessionError as error:
            raise AuthenticationError("FORBIDDEN") from error
        self.sessions.revoke(session.claims.session_id)
