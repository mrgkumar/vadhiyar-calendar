from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest

from app.repositories.google_sheets import GoogleSheetsRepository
from app.repositories.sheet_schema import SheetSchemaError


class FakeRequest:
    def __init__(self, result: dict[str, Any]):
        self.result = result
        self.kwargs: dict[str, Any] | None = None

    def execute(self) -> dict[str, Any]:
        return self.result


class FakeValues:
    def __init__(self, values: dict[str, list[list[Any]]]):
        self.values, self.last_append = values, None

    def get(self, **kwargs: Any) -> FakeRequest:
        self.last_get = kwargs
        return FakeRequest({"values": self.values[kwargs["range"].split("!")[0].strip("'")]})

    def append(self, **kwargs: Any) -> FakeRequest:
        self.last_append = kwargs
        return FakeRequest({"updates": {"updatedRows": len(kwargs["body"]["values"])}})


class FakeSpreadsheets:
    def __init__(self, values: dict[str, list[list[Any]]], titles: list[str]):
        self._values = FakeValues(values)
        self._titles = titles

    def values(self) -> FakeValues:
        return self._values

    def get(self, **kwargs: Any) -> FakeRequest:
        return FakeRequest({"sheets": [{"properties": {"title": title}} for title in self._titles]})


class FakeService:
    def __init__(self, values: dict[str, list[list[Any]]], titles: list[str]):
        self._spreadsheets = FakeSpreadsheets(values, titles)

    def spreadsheets(self) -> FakeSpreadsheets:
        return self._spreadsheets


def client_header() -> list[str]:
    return ["ClientID", "DisplayName", "FamilyName", "PreferredLanguage", "PreferredContactMethod", "AddressLine", "Locality", "City", "PostalCode", "MapsURL", "GeneralNotes", "PanchangamRitualProfileJSON", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "DeletedAt"]


def client_row(client_id: str) -> list[str]:
    return [client_id, "Fictional Client", "", "", "", "", "Fictional Locality", "", "", "", "", "{}", "ACTIVE", "1", "", "fixture", "", "fixture", ""]


def test_google_repository_reads_exact_headers_and_maps_rows() -> None:
    values = {"Clients": [client_header(), client_row(str(uuid4()))]}
    # Use a reduced schema to keep the fake focused while retaining exact validation.
    from app.repositories.sheet_schema import SheetSchema
    schema = SheetSchema({"Clients": client_header()})
    repo = GoogleSheetsRepository("fixture-sheet", FakeService(values, ["Clients"]), schema)
    rows = repo.list_rows("Clients")
    assert rows[0]["DisplayName"] == "Fictional Client"


def test_google_repository_exposes_canonical_typed_client_rows() -> None:
    from app.repositories.sheet_schema import SheetSchema
    client_id = str(uuid4())
    columns = client_header()
    schema = SheetSchema({"Clients": columns})
    typed = GoogleSheetsRepository(
        "fixture-sheet", FakeService({"Clients": [columns, client_row(client_id)]}, ["Clients"]), schema,
    ).list_typed_rows("Clients")
    assert str(typed[0].client_id) == client_id


def test_google_repository_exposes_typed_event_rows_with_decoded_state() -> None:
    from app.repositories.sheet_schema import SheetSchema
    event_id, client_id = str(uuid4()), str(uuid4())
    columns = [
        "EventID", "EventSeriesID", "OccurrenceKey", "OccurrenceSource", "OccurrenceOverride", "GeneratedFromSeriesVersion",
        "ClientID", "EventTypeID", "Title", "StartDateTimeUTC", "EndDateTimeUTC", "Timezone", "Location", "LocationPending",
        "MapsURL", "LifecycleStatus", "ClientConfirmationStatus", "AssistantCoverageStatus", "CoverageRequired", "ReadinessStatus",
        "ReadinessReasonJSON", "LastOperationalCalculatedAt", "Requirements", "AssistantVisibleNotes", "InternalNotes",
        "CalendarProjectionRequired", "CalendarEventID", "CalendarSyncStatus", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt",
        "UpdatedBy", "DeletedAt",
    ]
    row = {column: None for column in columns}
    row.update({
        "EventID": event_id, "OccurrenceSource": "MANUAL", "OccurrenceOverride": "FALSE", "ClientID": client_id,
        "Title": "Fictional ceremony", "StartDateTimeUTC": "2026-08-08T04:30:00+00:00", "Timezone": "Asia/Kolkata",
        "LocationPending": "TRUE", "LifecycleStatus": "CONFIRMED", "ClientConfirmationStatus": "CONFIRMED",
        "AssistantCoverageStatus": "NOT_REQUIRED", "CoverageRequired": "FALSE", "ReadinessStatus": "READY",
        "ReadinessReasonJSON": "[]", "CalendarProjectionRequired": "FALSE", "CalendarSyncStatus": "NOT_REQUIRED", "RecordState": "ACTIVE", "Version": "1",
    })
    typed = GoogleSheetsRepository(
        "fixture-sheet", FakeService({"Events": [columns, [row[column] for column in columns]]}, ["Events"]), SheetSchema({"Events": columns}),
    ).list_typed_rows("Events")
    assert str(typed[0].event_id) == event_id
    assert typed[0].location_pending is True
    assert typed[0].readiness_reason_json == []


def test_google_repository_verifies_worksheet_set_and_appends_schema_ordered_values() -> None:
    columns = client_header()
    from app.repositories.sheet_schema import SheetSchema
    schema = SheetSchema({"Clients": columns})
    service = FakeService({"Clients": [columns]}, ["Clients"])
    repo = GoogleSheetsRepository("fixture-sheet", service, schema)
    repo.verify_workbook()
    record = dict(zip(columns, client_row(str(uuid4())), strict=True))
    repo.append_rows("Clients", [record])
    assert service._spreadsheets._values.last_append["range"] == "'Clients'!A:S"
    assert service._spreadsheets._values.last_append["body"]["values"][0][12] == "ACTIVE"


def test_google_repository_rejects_worksheet_drift() -> None:
    from app.repositories.sheet_schema import SheetSchema
    schema = SheetSchema({"Clients": client_header()})
    service = FakeService({"Clients": [["ClientID"]]}, ["Clients"])
    with pytest.raises(SheetSchemaError, match="column drift"):
        GoogleSheetsRepository("fixture-sheet", service, schema).list_rows("Clients")


def test_google_repository_decodes_json_and_boolean_cells_from_values_api() -> None:
    from app.repositories.sheet_schema import SheetSchema
    schema = SheetSchema({"Fixture": ["FixtureID", "ConfigJSON", "Enabled"]})
    values = {"Fixture": [["FixtureID", "ConfigJSON", "Enabled"], ["fixture-1", '{"fictional":true}', "FALSE"]]}
    row = GoogleSheetsRepository("fixture-sheet", FakeService(values, ["Fixture"]), schema).list_rows("Fixture")[0]
    assert row == {"FixtureID": "fixture-1", "ConfigJSON": {"fictional": True}, "Enabled": False}


def test_google_repository_verification_rejects_duplicate_active_ids() -> None:
    columns = client_header()
    client_id = str(uuid4())
    service = FakeService({"Clients": [columns, client_row(client_id), client_row(client_id)]}, ["Clients"])
    from app.repositories.sheet_schema import SheetSchema
    with pytest.raises(SheetSchemaError, match="duplicate active ID"):
        GoogleSheetsRepository("fixture-sheet", service, SheetSchema({"Clients": columns})).verify_workbook()


def test_google_repository_append_rejects_duplicate_active_ids_before_write() -> None:
    columns = client_header()
    client_id = str(uuid4())
    service = FakeService({"Clients": [columns]}, ["Clients"])
    from app.repositories.sheet_schema import SheetSchema
    repo = GoogleSheetsRepository("fixture-sheet", service, SheetSchema({"Clients": columns}))
    record = dict(zip(columns, client_row(client_id), strict=True))
    with pytest.raises(SheetSchemaError, match="duplicate active ID"):
        repo.append_rows("Clients", [record, record])
    assert service._spreadsheets._values.last_append is None
