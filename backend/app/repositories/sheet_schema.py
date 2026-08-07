from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]


def load_sheet_schema() -> dict[str, list[str]]:
    return yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]


def load_enum_values() -> set[str]:
    values = json.loads((ROOT / "contracts/enums.json").read_text()).values()
    return {value for group in values for value in group if isinstance(value, str)}


class SheetSchemaError(ValueError):
    pass


class SheetSchema:
    def __init__(self, worksheets: dict[str, list[str]] | None = None) -> None:
        self.worksheets = worksheets or load_sheet_schema()

    def validate_headers(self, sheet_name: str, columns: list[str]) -> None:
        expected = self.worksheets.get(sheet_name)
        if expected is None:
            raise SheetSchemaError(f"unknown worksheet: {sheet_name}")
        if columns != expected:
            raise SheetSchemaError(f"column drift in {sheet_name}: expected {expected}, got {columns}")

    def validate_record(self, sheet_name: str, record: dict[str, Any]) -> None:
        expected = self.worksheets.get(sheet_name)
        if expected is None:
            raise SheetSchemaError(f"unknown worksheet: {sheet_name}")
        extra = set(record) - set(expected)
        if extra:
            raise SheetSchemaError(f"extra columns in {sheet_name}: {sorted(extra)}")
        missing = set(expected) - set(record)
        if missing:
            raise SheetSchemaError(f"missing columns in {sheet_name}: {sorted(missing)}")
        for key, value in record.items():
            if key.endswith("JSON") and value not in (None, ""):
                try:
                    json.loads(value) if isinstance(value, str) else json.dumps(value)
                except (TypeError, json.JSONDecodeError) as error:
                    raise SheetSchemaError(f"invalid JSON in {sheet_name}.{key}") from error


class InMemorySheetRepository:
    """Credential-free repository used by domain/repository tests only."""

    def __init__(self, workbook: dict[str, dict[str, Any]] | None = None, schema: SheetSchema | None = None) -> None:
        self.schema = schema or SheetSchema()
        self._workbook = workbook or {name: {"columns": columns, "rows": []} for name, columns in self.schema.worksheets.items()}

    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]:
        self._require_sheet(sheet_name)
        return [dict(row) for row in self._workbook[sheet_name]["rows"]]

    def append_rows(self, sheet_name: str, rows: list[dict[str, Any]]) -> None:
        self._require_sheet(sheet_name)
        for row in rows:
            self.schema.validate_record(sheet_name, row)
            self._workbook[sheet_name]["rows"].append(dict(row))

    def _require_sheet(self, sheet_name: str) -> None:
        if sheet_name not in self._workbook:
            raise SheetSchemaError(f"missing worksheet: {sheet_name}")
        self.schema.validate_headers(sheet_name, self._workbook[sheet_name]["columns"])
