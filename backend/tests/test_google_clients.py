import sys
import types

from app.google_clients import CALENDAR_SCOPE, SHEETS_SCOPE, build_calendar_service, build_sheets_service


def _install_google_stubs(monkeypatch):
    calls: list[tuple[str, object]] = []

    google = types.ModuleType("google")
    google_auth = types.ModuleType("google.auth")
    google_api = types.ModuleType("googleapiclient")
    discovery = types.ModuleType("googleapiclient.discovery")

    def default(*, scopes):
        calls.append(("adc", scopes))
        return object(), "fictional-project"

    def build(name, version, *, credentials, cache_discovery):
        calls.append(("build", (name, version, credentials, cache_discovery)))
        return {"name": name, "version": version}

    google_auth.default = default
    discovery.build = build
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.auth", google_auth)
    monkeypatch.setitem(sys.modules, "googleapiclient", google_api)
    monkeypatch.setitem(sys.modules, "googleapiclient.discovery", discovery)
    return calls


def test_sheets_factory_uses_only_adc_and_sheets_scope(monkeypatch) -> None:
    calls = _install_google_stubs(monkeypatch)

    service = build_sheets_service()

    assert service == {"name": "sheets", "version": "v4"}
    assert calls[0] == ("adc", [SHEETS_SCOPE])
    assert calls[1][0] == "build"


def test_calendar_factory_uses_only_adc_and_calendar_events_scope(monkeypatch) -> None:
    calls = _install_google_stubs(monkeypatch)

    service = build_calendar_service()

    assert service == {"name": "calendar", "version": "v3"}
    assert calls[0] == ("adc", [CALENDAR_SCOPE])
    assert calls[1][0] == "build"


def test_service_scopes_do_not_include_browser_or_drive_permissions() -> None:
    assert "drive" not in SHEETS_SCOPE
    assert "calendar" not in SHEETS_SCOPE
    assert "spreadsheets" not in CALENDAR_SCOPE
    assert "userinfo" not in CALENDAR_SCOPE
