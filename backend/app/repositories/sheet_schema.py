from __future__ import annotations

import json
from collections import Counter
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

    def validate_workbook(self, workbook: dict[str, dict[str, Any]]) -> None:
        """Validate cross-row invariants before a workbook is trusted.

        ``verify_sheets.py`` uses the same contract-level checks for exported
        workbooks; keeping this smaller shared gate in the repository prevents
        a live adapter from accepting a workbook that only passes header
        validation.
        """
        enum_values = json.loads((ROOT / "contracts/enums.json").read_text())
        enum_columns = {
            ("Users", "Role"): "roles", ("Clients", "RecordState"): "recordStates",
            ("ClientContacts", "ContactType"): "contactTypes", ("ClientContacts", "RecordState"): "recordStates",
            ("ClientImportantDates", "DateMode"): "importantDateModes", ("ClientImportantDates", "RecordState"): "recordStates",
            ("Colleagues", "RecordState"): "recordStates", ("ColleagueContacts", "ContactType"): "contactTypes",
            ("ColleagueContacts", "RecordState"): "recordStates", ("EventTypes", "RecordState"): "recordStates",
            ("EventSeries", "RecurrenceMode"): "recurrenceModes", ("EventSeries", "SeriesHealthStatus"): "seriesHealthStatuses",
            ("EventSeries", "RecordState"): "recordStates", ("PanchangamDates", "Paksha"): "pakshaValues",
            ("PanchangamDates", "RecordState"): "recordStates", ("Events", "OccurrenceSource"): "occurrenceSources",
            ("Events", "LifecycleStatus"): "eventLifecycleStatuses", ("Events", "ClientConfirmationStatus"): "clientConfirmationStatuses",
            ("Events", "AssistantCoverageStatus"): "assistantCoverageStatuses", ("Events", "ReadinessStatus"): "eventReadinessStatuses",
            ("Events", "RecordState"): "recordStates", ("EventAssignments", "AssignmentStatus"): "assignmentStatuses",
            ("Tasks", "RelatedEntityType"): "taskRelatedEntityTypes", ("Tasks", "TaskStatus"): "taskStatuses",
            ("DetectedConflicts", "ConflictType"): "operationalConflictTypes", ("DetectedConflicts", "Severity"): "operationalConflictSeverities",
            ("DetectedConflicts", "ConflictStatus"): "operationalConflictStatuses", ("OutreachLog", "Channel"): "outreachChannels",
            ("IntakeRequests", "RequestType"): "intakeRequestTypes", ("IntakeRequests", "IntakeStatus"): "intakeStatuses",
            ("SyncChanges", "Operation"): "syncOperations", ("CalendarSyncQueue", "Operation"): "calendarQueueOperations",
            ("CalendarSyncQueue", "Status"): "calendarSyncStatuses",
        }
        for sheet_name, expected_columns in self.worksheets.items():
            table = workbook.get(sheet_name)
            if table is None:
                raise SheetSchemaError(f"missing worksheet: {sheet_name}")
            columns = table.get("columns", [])
            self.validate_headers(sheet_name, list(columns))
            rows = table.get("rows", [])
            for index, row in enumerate(rows, start=2):
                if not isinstance(row, dict):
                    raise SheetSchemaError(f"{sheet_name} row {index}: not an object")
                self.validate_record(sheet_name, row)
                for (mapped_sheet, column), enum_name in enum_columns.items():
                    if mapped_sheet == sheet_name and row.get(column) not in (None, "") and row[column] not in enum_values[enum_name]:
                        raise SheetSchemaError(f"{sheet_name} row {index}: unknown {enum_name} value {column}={row[column]}")

        primary_ids = {
            "Users": "UserID", "Clients": "ClientID", "ClientContacts": "ClientContactID", "ClientImportantDates": "ClientImportantDateID",
            "Colleagues": "ColleagueID", "ColleagueContacts": "ColleagueContactID", "EventTypes": "EventTypeID", "EventSeries": "EventSeriesID",
            "PanchangamDates": "PanchangamDateID", "Events": "EventID", "EventAssignments": "AssignmentID", "Tasks": "TaskID",
            "ConflictRules": "RuleID", "DetectedConflicts": "ConflictID", "OutreachLog": "OutreachID", "IntakeRequests": "IntakeRequestID",
            "ProcessedRequests": "RequestID", "CalendarSyncQueue": "QueueID", "AuditLog": "AuditID",
        }
        for sheet_name, id_column in primary_ids.items():
            rows = [row for row in workbook.get(sheet_name, {}).get("rows", []) if not row.get("DeletedAt")]
            duplicates = [value for value, count in Counter(row.get(id_column) for row in rows if row.get(id_column)).items() if count > 1]
            if duplicates:
                raise SheetSchemaError(f"duplicate active ID: {sheet_name}.{id_column}={duplicates[0]}")

        foreign_keys = {
            ("ClientContacts", "ClientID"): ("Clients", "ClientID"), ("ClientImportantDates", "ClientID"): ("Clients", "ClientID"),
            ("ClientImportantDates", "LinkedEventSeriesID"): ("EventSeries", "EventSeriesID"), ("EventSeries", "ClientID"): ("Clients", "ClientID"),
            ("EventSeries", "EventTypeID"): ("EventTypes", "EventTypeID"), ("Events", "EventSeriesID"): ("EventSeries", "EventSeriesID"),
            ("Events", "ClientID"): ("Clients", "ClientID"), ("Events", "EventTypeID"): ("EventTypes", "EventTypeID"),
            ("EventAssignments", "EventID"): ("Events", "EventID"), ("EventAssignments", "ColleagueID"): ("Colleagues", "ColleagueID"),
            ("Tasks", "AssignedUserID"): ("Users", "UserID"), ("DetectedConflicts", "EventID"): ("Events", "EventID"),
            ("DetectedConflicts", "RelatedEventID"): ("Events", "EventID"), ("DetectedConflicts", "ColleagueID"): ("Colleagues", "ColleagueID"),
            ("DetectedConflicts", "RuleID"): ("ConflictRules", "RuleID"), ("CalendarSyncQueue", "EventID"): ("Events", "EventID"),
            ("ProcessedRequests", "UserID"): ("Users", "UserID"), ("AuditLog", "UserID"): ("Users", "UserID"),
        }
        for (child_sheet, child_column), (parent_sheet, parent_column) in foreign_keys.items():
            parent_values = {row.get(parent_column) for row in workbook.get(parent_sheet, {}).get("rows", []) if not row.get("DeletedAt")}
            for row in workbook.get(child_sheet, {}).get("rows", []):
                value = row.get(child_column)
                if value and value not in parent_values:
                    raise SheetSchemaError(f"foreign-key violation: {child_sheet}.{child_column}={value} missing in {parent_sheet}")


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
