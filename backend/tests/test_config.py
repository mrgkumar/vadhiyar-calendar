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
