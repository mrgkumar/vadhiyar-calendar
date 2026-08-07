from __future__ import annotations

from typing import Any


SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"
CALENDAR_SCOPE = "https://www.googleapis.com/auth/calendar.events"


class GoogleDependencyUnavailable(RuntimeError):
    """The optional Google client libraries are not installed."""


def build_sheets_service() -> Any:
    """Build a Sheets API client using ADC, never frontend/user credentials."""
    try:
        from google.auth import default
        from googleapiclient.discovery import build
    except ImportError as error:
        raise GoogleDependencyUnavailable(
            "install backend[google] before configuring the credentialed Sheets adapter"
        ) from error
    credentials, _ = default(scopes=[SHEETS_SCOPE])
    return build("sheets", "v4", credentials=credentials, cache_discovery=False)


def build_calendar_service() -> Any:
    """Build a Calendar API client with service-identity credentials only."""
    try:
        from google.auth import default
        from googleapiclient.discovery import build
    except ImportError as error:
        raise GoogleDependencyUnavailable(
            "install backend[google] before configuring the credentialed Calendar adapter"
        ) from error
    credentials, _ = default(scopes=[CALENDAR_SCOPE])
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)
