from pathlib import Path
import re
from typing import Any

import yaml

from scripts.bootstrap_sheets import ROOT, apply_bootstrap, build_bootstrap_plan, credential_free_workbook, existing_header


class _Request:
    def __init__(self, callback):
        self.callback = callback

    def execute(self):
        return self.callback()


class _FakeValues:
    def __init__(self, tables: dict[str, list[list[Any]]]):
        self.tables = tables

    @staticmethod
    def _title(range_name: str) -> str:
        return re.search(r"'([^']+)'!", range_name).group(1)

    def get(self, *, range: str, **_kwargs):
        return _Request(lambda: {"values": self.tables.get(self._title(range), [])})

    def update(self, *, range: str, body: dict[str, Any], **_kwargs):
        title = self._title(range)
        return _Request(lambda: self.tables.__setitem__(title, list(body["values"])))

    def append(self, *, range: str, body: dict[str, Any], **_kwargs):
        title = self._title(range)

        def write():
            self.tables.setdefault(title, []).extend(body["values"])
            return {}

        return _Request(write)


class _FakeSpreadsheets:
    def __init__(self):
        self.tables: dict[str, list[list[Any]]] = {}
        self._values = _FakeValues(self.tables)

    def values(self):
        return self._values

    def get(self, **_kwargs):
        return _Request(lambda: {"sheets": [{"properties": {"title": title}} for title in self.tables]})

    def batchUpdate(self, *, body: dict[str, Any], **_kwargs):
        def create():
            for request in body["requests"]:
                title = request["addSheet"]["properties"]["title"]
                self.tables.setdefault(title, [])
            return {}

        return _Request(create)


class _FakeService:
    def __init__(self):
        self.api = _FakeSpreadsheets()

    def spreadsheets(self):
        return self.api


def test_bootstrap_plan_creates_missing_sheets_and_blank_headers_only() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    first = next(iter(schema))
    plan = build_bootstrap_plan(schema, {first}, {first: schema[first]})
    assert len(plan["addSheets"]) == len(schema) - 1
    assert all(item["addSheet"]["properties"]["title"] != first for item in plan["addSheets"])
    assert all(item["sheet"] != first for item in plan["headerUpdates"])


def test_bootstrap_plan_rejects_existing_header_drift() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    first = next(iter(schema))
    try:
        build_bootstrap_plan(schema, {first}, {first: ["wrong"]})
    except ValueError as error:
        assert str(error) == f"existing worksheet has header drift: {first}"
    else:
        raise AssertionError("header drift must fail before any apply request")


def test_bootstrap_rejects_data_below_a_blank_header() -> None:
    try:
        existing_header("Clients", [[], ["unexpected-data"]])
    except ValueError as error:
        assert str(error) == "existing worksheet has data but no header: Clients"
    else:
        raise AssertionError("headerless data must not be overwritten")


def test_credential_free_plan_contains_the_same_defaults_as_apply() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    workbook = credential_free_workbook(schema)
    assert len(workbook["worksheets"]["SystemState"]["rows"]) == 4
    assert len(workbook["worksheets"]["EventTypes"]["rows"]) == 5
    assert len(workbook["worksheets"]["ConflictRules"]["rows"]) == 4


def test_apply_bootstrap_runs_against_fake_sheets_and_is_idempotent(monkeypatch) -> None:
    fake = _FakeService()
    monkeypatch.setattr("app.google_clients.build_sheets_service", lambda: fake)
    first = apply_bootstrap("fictional-sheet")
    second = apply_bootstrap("fictional-sheet")
    assert first == (21, 21, 13)
    assert second == (0, 0, 0)
    assert len(fake.api.tables["SystemState"]) == 5
    assert len(fake.api.tables["EventTypes"]) == 6
    assert len(fake.api.tables["ConflictRules"]) == 5
