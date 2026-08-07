from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.auth.interfaces import IdentityVerificationError
from app.auth.models import VerifiedGoogleIdentity


TokenVerify = Callable[[str, str], dict[str, Any]]


class GoogleIdentityVerifier:
    """Verify GIS ID tokens server-side against the configured client ID."""

    def __init__(self, client_id: str, token_verify: TokenVerify | None = None) -> None:
        if not client_id.strip():
            raise ValueError("Google OAuth client ID is required")
        self.client_id = client_id
        self._token_verify = token_verify or self._default_token_verify

    def verify(self, credential: str) -> VerifiedGoogleIdentity:
        if not credential.strip():
            raise IdentityVerificationError("credential is empty")
        try:
            payload = self._token_verify(credential, self.client_id)
        except Exception as error:
            raise IdentityVerificationError("Google ID token verification failed") from error
        if payload.get("email_verified") is not True:
            raise IdentityVerificationError("Google email is not verified")
        subject = payload.get("sub")
        email = payload.get("email")
        display_name = payload.get("name") or payload.get("given_name") or email
        if not all(isinstance(value, str) and value.strip() for value in (subject, email, display_name)):
            raise IdentityVerificationError("Google ID token is missing required identity claims")
        return VerifiedGoogleIdentity(subject=subject, email=email, display_name=display_name)

    @staticmethod
    def _default_token_verify(credential: str, client_id: str) -> dict[str, Any]:
        try:
            from google.auth.transport import requests
            from google.oauth2 import id_token
        except ImportError as error:
            raise IdentityVerificationError("Google identity dependencies are not installed") from error
        return dict(id_token.verify_oauth2_token(credential, requests.Request(), client_id))
