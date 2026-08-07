from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.auth.models import ApplicationUser, AuthenticatedSession, SessionClaims


class SessionError(ValueError):
    pass


class SessionManager:
    """Signed session cookie manager with revocable server-side session records."""

    def __init__(self, secret: str, lifetime: timedelta = timedelta(hours=8)) -> None:
        if len(secret) < 16:
            raise ValueError("session secret must contain at least 16 characters")
        self.secret = secret.encode()
        self.lifetime = lifetime
        self._sessions: dict[str, AuthenticatedSession] = {}

    def create(self, user: ApplicationUser) -> tuple[str, AuthenticatedSession]:
        now = datetime.now(UTC)
        claims = SessionClaims(
            session_id=secrets.token_urlsafe(24), user_id=user.user_id,
            google_subject=user.google_subject, role=user.role,
            csrf_token=secrets.token_urlsafe(24), issued_at=now,
            expires_at=now + self.lifetime,
        )
        session = AuthenticatedSession(claims=claims, user=user)
        self._sessions[claims.session_id] = session
        return self._sign(claims), session

    def read(self, token: str) -> AuthenticatedSession:
        try:
            encoded, signature = token.split(".", 1)
            expected = self._signature(encoded)
            if not hmac.compare_digest(signature, expected):
                raise SessionError("invalid session signature")
            claims = SessionClaims.model_validate_json(self._decode(encoded))
        except (ValueError, TypeError, json.JSONDecodeError) as error:
            raise SessionError("invalid session") from error
        if claims.expires_at <= datetime.now(UTC):
            self.revoke(claims.session_id)
            raise SessionError("expired session")
        session = self._sessions.get(claims.session_id)
        if session is None:
            raise SessionError("revoked session")
        return session

    def revoke(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def refresh_user(self, session_id: str, user: ApplicationUser) -> AuthenticatedSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise SessionError("revoked session")
        refreshed = AuthenticatedSession(claims=session.claims, user=user)
        self._sessions[session_id] = refreshed
        return refreshed

    def verify_csrf(self, session: AuthenticatedSession, supplied: str | None) -> None:
        if not supplied or not hmac.compare_digest(supplied, session.claims.csrf_token):
            raise SessionError("invalid CSRF token")

    def _sign(self, claims: SessionClaims) -> str:
        encoded = self._encode(claims.model_dump_json())
        return f"{encoded}.{self._signature(encoded)}"

    def _signature(self, encoded: str) -> str:
        return base64.urlsafe_b64encode(hmac.new(self.secret, encoded.encode(), hashlib.sha256).digest()).decode().rstrip("=")

    @staticmethod
    def _encode(value: str) -> str:
        return base64.urlsafe_b64encode(value.encode()).decode().rstrip("=")

    @staticmethod
    def _decode(value: str) -> str:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4)).decode()
