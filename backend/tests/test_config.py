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
