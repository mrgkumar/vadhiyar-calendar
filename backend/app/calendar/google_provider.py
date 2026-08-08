from __future__ import annotations

from datetime import UTC
from typing import Any

from app.calendar.service import CalendarEvent, CalendarProviderError


class GoogleCalendarProvider:
    """Outward-only Calendar adapter using backend service-identity credentials.

    The deterministic event ID makes an ambiguous create retry converge on the
    same external event instead of creating a second projection.
    """

    def __init__(self, service: Any, calendar_id: str) -> None:
        if not calendar_id.strip():
            raise ValueError("calendar_id is required")
        self.service = service
        self.calendar_id = calendar_id

    def create(self, event: CalendarEvent) -> str:
        if event.end_datetime_utc is None:
            raise CalendarProviderError("EVENT_END_REQUIRED", "Calendar projection requires an event end time", retryable=False)
        external_id = event.event_id.hex
        body = self._body(event)
        body["id"] = external_id
        try:
            created = self.service.events().insert(calendarId=self.calendar_id, body=body).execute()
            return str(created.get("id") or external_id)
        except Exception as error:
            if self._status(error) == 409:
                try:
                    self.service.events().get(calendarId=self.calendar_id, eventId=external_id).execute()
                    return external_id
                except Exception:
                    pass
            raise self._provider_error(error, "CALENDAR_CREATE_FAILED") from error

    def update(self, calendar_event_id: str, event: CalendarEvent) -> None:
        if event.end_datetime_utc is None:
            raise CalendarProviderError("EVENT_END_REQUIRED", "Calendar projection requires an event end time", retryable=False)
        try:
            self.service.events().patch(calendarId=self.calendar_id, eventId=calendar_event_id, body=self._body(event)).execute()
        except Exception as error:
            raise self._provider_error(error, "CALENDAR_UPDATE_FAILED") from error

    def delete(self, calendar_event_id: str) -> None:
        try:
            self.service.events().delete(calendarId=self.calendar_id, eventId=calendar_event_id).execute()
        except Exception as error:
            if self._status(error) == 404:
                return
            raise self._provider_error(error, "CALENDAR_DELETE_FAILED") from error

    @staticmethod
    def _body(event: CalendarEvent) -> dict[str, Any]:
        assert event.end_datetime_utc is not None
        return {
            "summary": event.title,
            "start": {"dateTime": event.start_datetime_utc.astimezone(UTC).isoformat(), "timeZone": event.timezone},
            "end": {"dateTime": event.end_datetime_utc.astimezone(UTC).isoformat(), "timeZone": event.timezone},
            # Reminder delivery is delegated to the dedicated Calendar's
            # configured default. The application never treats Calendar as
            # authoritative and never asks browser users for Calendar scope.
            "reminders": {"useDefault": True},
            **({"location": event.location} if event.location else {}),
        }

    @staticmethod
    def _status(error: Exception) -> int | None:
        response = getattr(error, "resp", None)
        value = getattr(response, "status", None)
        return int(value) if isinstance(value, int) else None

    @classmethod
    def _provider_error(cls, error: Exception, fallback: str) -> CalendarProviderError:
        status = cls._status(error)
        retryable = status is None or status == 429 or status >= 500
        code = "CALENDAR_RATE_LIMITED" if status == 429 else fallback
        if status == 403:
            code = "CALENDAR_PERMISSION_DENIED"
            retryable = False
        if status == 404:
            code = "CALENDAR_NOT_FOUND"
            retryable = False
        return CalendarProviderError(code, f"Google Calendar request failed ({status or 'unknown'})", retryable=retryable)
