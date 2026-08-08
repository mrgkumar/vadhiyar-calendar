import pytest

from app.config import Settings


def test_configuration_is_explicit_and_typed() -> None:
    settings = Settings(
        google_oauth_client_id="public-client",
        operational_spreadsheet_id="ops-sheet",
        calendar_id="calendar",
        panchangam_source_spreadsheet_id="panchangam-sheet",
        session_secret="a-development-secret-long-enough",
    )
    assert settings.environment == "local"
    assert settings.default_timezone == "Asia/Kolkata"
    assert settings.session_cookie_secure is False
    assert settings.session_cookie_samesite == "lax"


def test_origins_are_canonicalized_for_browser_origin_comparisons() -> None:
    settings = Settings(app_origin="http://localhost:5173/", api_origin="http://localhost:8000/")
    assert settings.app_origin == "http://localhost:5173"
    assert settings.api_origin == "http://localhost:8000"


@pytest.mark.parametrize("origin", ["localhost:5173", "http://localhost:5173/path", "https://user:pass@example.test"])
def test_origins_reject_non_origin_values(origin: str) -> None:
    with pytest.raises(ValueError, match="origins"):
        Settings(app_origin=origin)


def test_credential_free_local_configuration_does_not_require_google_identifiers() -> None:
    settings = Settings()
    assert settings.auth_mode == "unavailable"
    assert settings.google_oauth_client_id == ""
    assert settings.session_secret == "local-development-session-secret"


def test_production_configuration_fails_closed_without_google_and_https() -> None:
    with pytest.raises(ValueError, match="production requires auth_mode=google"):
        Settings(environment="production", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough")

    with pytest.raises(ValueError, match="secure session cookies"):
        Settings(environment="production", auth_mode="google", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough", app_origin="https://app.example.test", api_origin="https://api.example.test")

    settings = Settings(environment="production", auth_mode="google", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough", app_origin="https://app.example.test", api_origin="https://api.example.test", session_cookie_secure=True, google_mutations_enabled=True)
    assert settings.environment == "production"


def test_production_configuration_requires_explicit_google_mutation_approval() -> None:
    with pytest.raises(ValueError, match="GOOGLE_MUTATIONS_ENABLED"):
        Settings(environment="production", auth_mode="google", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough", app_origin="https://app.example.test", api_origin="https://api.example.test", session_cookie_secure=True)


def test_samesite_none_requires_secure_cookies() -> None:
    with pytest.raises(ValueError, match="SameSite=None"):
        Settings(environment="production", auth_mode="google", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough", app_origin="https://app.example.test", api_origin="https://api.example.test", session_cookie_samesite="none", google_mutations_enabled=True)


def test_production_configuration_rejects_placeholder_external_identifiers() -> None:
    with pytest.raises(ValueError, match="configured values"):
        Settings(environment="production", auth_mode="google", google_oauth_client_id="replace-with-public-client-id", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="a-development-secret-long-enough", app_origin="https://app.example.test", api_origin="https://api.example.test", session_cookie_secure=True, google_mutations_enabled=True)


def test_production_configuration_rejects_placeholder_session_secret() -> None:
    with pytest.raises(ValueError, match="SESSION_SECRET"):
        Settings(environment="production", auth_mode="google", google_oauth_client_id="public-client", operational_spreadsheet_id="ops-sheet", calendar_id="calendar", panchangam_source_spreadsheet_id="panchangam-sheet", session_secret="replace-with-secret", app_origin="https://app.example.test", api_origin="https://api.example.test", session_cookie_secure=True, google_mutations_enabled=True)
