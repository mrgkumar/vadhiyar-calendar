from datetime import UTC, datetime
from uuid import uuid4

import pytest

from app.calendar.google_provider import GoogleCalendarProvider
from app.calendar.service import CalendarEvent, CalendarProviderError
from app.models.enums import CalendarSyncStatus, EventLifecycleStatus


class FakeRequest:
    def __init__(self, response=None, error=None):
        self.response, self.error = response, error

    def execute(self):
        if self.error:
            raise self.error
        return self.response or {}


class FakeEvents:
    def __init__(self):
        self.calls = []
        self.create_response = {"id": "external-event"}

    def insert(self, **kwargs): self.calls.append(("insert", kwargs)); return FakeRequest(self.create_response)
    def patch(self, **kwargs): self.calls.append(("patch", kwargs)); return FakeRequest()
    def delete(self, **kwargs): self.calls.append(("delete", kwargs)); return FakeRequest()
    def get(self, **kwargs): self.calls.append(("get", kwargs)); return FakeRequest({"id": kwargs["eventId"]})


class FakeService:
    def __init__(self): self.events_api = FakeEvents()
    def events(self): return self.events_api


def event(**overrides):
    values = {"event_id": uuid4(), "title": "Fictional Ceremony", "start_datetime_utc": datetime(2026, 8, 7, 10, tzinfo=UTC), "end_datetime_utc": datetime(2026, 8, 7, 11, tzinfo=UTC), "timezone": "Asia/Kolkata", "lifecycle_status": EventLifecycleStatus.CONFIRMED, "calendar_projection_required": True, "calendar_sync_status": CalendarSyncStatus.PENDING}
    values.update(overrides)
    return CalendarEvent(**values)


def test_google_provider_uses_deterministic_external_id_and_maps_projection_fields():
    service = FakeService(); provider = GoogleCalendarProvider(service, "fictional-calendar")
    item = event()
    assert provider.create(item) == "external-event"
    operation, request = service.events_api.calls[0]
    assert operation == "insert" and request["calendarId"] == "fictional-calendar"
    assert request["body"]["id"] == item.event_id.hex
    assert request["body"]["summary"] == "Fictional Ceremony"
    assert request["body"]["reminders"] == {"useDefault": True}
    provider.update("external-event", item)
    provider.delete("external-event")
    assert [call[0] for call in service.events_api.calls] == ["insert", "patch", "delete"]


def test_google_provider_rejects_missing_end_time_without_external_write():
    service = FakeService(); provider = GoogleCalendarProvider(service, "fictional-calendar")
    with pytest.raises(CalendarProviderError, match="end time"):
        provider.create(event(end_datetime_utc=None))
    assert service.events_api.calls == []
