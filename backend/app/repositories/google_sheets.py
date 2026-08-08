from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any, Protocol

from pydantic import BaseModel

from app.repositories.row_mapper import RowMapper
from app.repositories.sheet_schema import SheetSchema, SheetSchemaError


class GoogleSheetsService(Protocol):
    def spreadsheets(self) -> Any: ...


class GoogleSheetsRepository:
    """Schema-enforcing Google Sheets adapter.

    The Google API service is injected so importing the backend does not require
    credentials or a Google SDK. Production composition should create a service
    with a least-privilege service identity; browser code never uses this class.
    """

    def __init__(self, spreadsheet_id: str, service: GoogleSheetsService,
                 schema: SheetSchema | None = None) -> None:
        if not spreadsheet_id.strip():
            raise ValueError("spreadsheet_id is required")
        self.spreadsheet_id = spreadsheet_id
        self.service = service
        self.schema = schema or SheetSchema()
        self.row_mapper = RowMapper()

    def verify_workbook(self) -> None:
        response = self.service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id,
            fields="sheets.properties.title",
        ).execute()
        actual = {sheet["properties"]["title"] for sheet in response.get("sheets", [])}
        expected = set(self.schema.worksheets)
        missing = expected - actual
        extra = actual - expected
        if missing or extra:
            raise SheetSchemaError(f"workbook worksheet drift: missing={sorted(missing)}, extra={sorted(extra)}")
        workbook: dict[str, dict[str, Any]] = {}
        for sheet_name in self.schema.worksheets:
            headers, rows = self._read_rows(sheet_name)
            workbook[sheet_name] = {"columns": headers, "rows": rows}
        self.schema.validate_workbook(workbook)

    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]:
        return self._read_rows(sheet_name)[1]

    def list_typed_rows(self, sheet_name: str) -> list[BaseModel]:
        """Return canonical Pydantic row models for typed operational sheets."""
        return self.row_mapper.parse_many(sheet_name, self.list_rows(sheet_name))

    def workbook_snapshot(self) -> dict[str, dict[str, Any]]:
        """Read the exact workbook shape used by the transactional preflight."""
        return {name: {"columns": list(columns), "rows": self.list_rows(name)} for name, columns in self.schema.worksheets.items()}

    def sheet_ids(self) -> dict[str, int]:
        response = self.service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id,
            fields="sheets.properties(sheetId,title)",
        ).execute()
        return {str(item["properties"]["title"]): int(item["properties"]["sheetId"])
                for item in response.get("sheets", [])}

    def append_rows(self, sheet_name: str, rows: list[dict[str, Any]]) -> None:
        expected = self._expected_columns(sheet_name)
        for row in rows:
            self.schema.validate_record(sheet_name, row)
        if not rows:
            return
        candidate = self.workbook_snapshot()
        candidate[sheet_name]["rows"].extend(dict(row) for row in rows)
        self.schema.validate_workbook(candidate)
        values = [[_cell_value(row[column]) for column in expected] for row in rows]
        self.service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=_range(sheet_name, 1, len(expected)),
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"majorDimension": "ROWS", "values": values},
        ).execute()

    def _read_rows(self, sheet_name: str) -> tuple[list[str], list[dict[str, Any]]]:
        expected = self._expected_columns(sheet_name)
        response = self.service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=_range(sheet_name, 1, len(expected)),
            majorDimension="ROWS",
        ).execute()
        values = response.get("values", [])
        if not values:
            raise SheetSchemaError(f"worksheet {sheet_name} has no header row")
        headers = list(values[0])
        self.schema.validate_headers(sheet_name, headers)
        rows: list[dict[str, Any]] = []
        for raw in values[1:]:
            padded = list(raw) + [""] * (len(headers) - len(raw))
            if len(raw) > len(headers):
                raise SheetSchemaError(f"extra cells in {sheet_name} row")
            if all(value in (None, "") for value in padded):
                continue
            record = {column: _decode_cell(column, value) for column, value in zip(headers, padded, strict=True)}
            self.schema.validate_record(sheet_name, record)
            rows.append(record)
        return headers, rows

    def _expected_columns(self, sheet_name: str) -> list[str]:
        expected = self.schema.worksheets.get(sheet_name)
        if expected is None:
            raise SheetSchemaError(f"unknown worksheet: {sheet_name}")
        return expected


def _column_name(number: int) -> str:
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def _range(sheet_name: str, first_column: int, last_column: int) -> str:
    escaped = sheet_name.replace("'", "''")
    return f"'{escaped}'!{_column_name(first_column)}:{_column_name(last_column)}"


def _cell_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (dict, list)):
        return json.dumps(value, separators=(",", ":"), sort_keys=True)
    return str(value)


# Google Sheets returns all values as display strings unless a caller requests
# a typed render option. The repository owns this physical-format conversion so
# services receive the same dict/list/bool values as the in-memory repository.
_BOOLEAN_COLUMNS = {
    "Active", "Enabled", "IsPrimary", "WhatsAppEnabled", "DefaultCoverageRequired",
    "IsAmavasya", "Verified", "OccurrenceOverride", "LocationPending", "CoverageRequired",
    "CalendarProjectionRequired", "IsBlocking",
}


def _decode_cell(column: str, value: Any) -> Any:
    if value in (None, ""):
        return None if value is None else ""
    if column in _BOOLEAN_COLUMNS and isinstance(value, str):
        normalized = value.strip().upper()
        if normalized == "TRUE":
            return True
        if normalized == "FALSE":
            return False
    if column.endswith("JSON") and isinstance(value, str):
        return json.loads(value)
    return value
