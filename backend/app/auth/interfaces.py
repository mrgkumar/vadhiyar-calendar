from __future__ import annotations

from typing import Protocol

from app.auth.models import ApplicationUser, VerifiedGoogleIdentity


class IdentityVerificationError(ValueError):
    pass


class IdentityVerifier(Protocol):
    def verify(self, credential: str) -> VerifiedGoogleIdentity: ...


class UserDirectory(Protocol):
    def find_active_by_subject(self, subject: str) -> ApplicationUser | None: ...


class UnavailableIdentityVerifier:
    """Production-safe default until Google ID-token verification is configured."""

    def verify(self, credential: str) -> VerifiedGoogleIdentity:
        raise IdentityVerificationError("Google identity verification is not configured")


class InMemoryUserDirectory:
    def __init__(self, users: list[ApplicationUser] | None = None) -> None:
        self.users = {user.google_subject: user for user in users or []}

    def find_active_by_subject(self, subject: str) -> ApplicationUser | None:
        user = self.users.get(subject)
        return user if user and user.active else None
