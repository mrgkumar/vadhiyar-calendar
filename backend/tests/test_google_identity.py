from typing import Any

import pytest

from app.auth.google_identity import GoogleIdentityVerifier
from app.auth.interfaces import IdentityVerificationError


def test_google_verifier_maps_verified_claims_and_checks_audience() -> None:
    seen: dict[str, str] = {}

    def verify(token: str, audience: str) -> dict[str, Any]:
        seen.update(token=token, audience=audience)
        return {"sub": "google-sub", "email": "demo@example.test", "name": "Demo User", "email_verified": True}

    identity = GoogleIdentityVerifier("demo-client-id", verify).verify("id-token")
    assert identity.subject == "google-sub"
    assert seen == {"token": "id-token", "audience": "demo-client-id"}


@pytest.mark.parametrize("payload", [
    {"sub": "sub", "email": "demo@example.test", "name": "User", "email_verified": False},
    {"email": "demo@example.test", "name": "User", "email_verified": True},
])
def test_google_verifier_rejects_unverified_or_incomplete_claims(payload: dict[str, Any]) -> None:
    with pytest.raises(IdentityVerificationError):
        GoogleIdentityVerifier("demo-client-id", lambda _token, _audience: payload).verify("id-token")


def test_google_verifier_wraps_provider_failures() -> None:
    def fail(_token: str, _audience: str) -> dict[str, Any]:
        raise RuntimeError("provider failure")

    with pytest.raises(IdentityVerificationError):
        GoogleIdentityVerifier("demo-client-id", fail).verify("id-token")
