#!/usr/bin/env python3
"""Verify a credential-free workbook export.

Input format: {"worksheets": {"Clients": {"columns": [...], "rows": [...]}}}
The same checks are used by the future Google Sheets adapter after metadata is read.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]


def verify(payload: dict[str, Any]) -> list[str]:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    actual = payload.get("worksheets", {})
    errors: list[str] = []
    for name, expected_columns in schema.items():
        if name not in actual:
            errors.append(f"missing worksheet: {name}")
            continue
        if actual[name].get("columns") != expected_columns:
            errors.append(f"column drift: {name}")
    for name in set(actual) - set(schema):
        errors.append(f"extra worksheet: {name}")

    enum_values = json.loads((ROOT / "contracts/enums.json").read_text())
    enum_columns: dict[tuple[str, str], str] = {
        ("Users", "Role"): "roles",
        ("Clients", "RecordState"): "recordStates",
        ("ClientContacts", "ContactType"): "contactTypes",
        ("ClientContacts", "RecordState"): "recordStates",
        ("ClientImportantDates", "RecordState"): "recordStates",
        ("Colleagues", "RecordState"): "recordStates",
        ("ColleagueContacts", "ContactType"): "contactTypes",
        ("ColleagueContacts", "RecordState"): "recordStates",
        ("EventTypes", "RecordState"): "recordStates",
        ("EventSeries", "RecurrenceMode"): "recurrenceModes",
        ("EventSeries", "SeriesHealthStatus"): "seriesHealthStatuses",
        ("EventSeries", "RecordState"): "recordStates",
        ("PanchangamDates", "Paksha"): "pakshaValues",
        ("PanchangamDates", "RecordState"): "recordStates",
        ("Events", "OccurrenceSource"): "occurrenceSources",
        ("Events", "LifecycleStatus"): "eventLifecycleStatuses",
        ("Events", "ClientConfirmationStatus"): "clientConfirmationStatuses",
        ("Events", "AssistantCoverageStatus"): "assistantCoverageStatuses",
        ("Events", "ReadinessStatus"): "eventReadinessStatuses",
        ("Events", "RecordState"): "recordStates",
        ("EventAssignments", "AssignmentStatus"): "assignmentStatuses",
        ("Tasks", "RelatedEntityType"): "taskRelatedEntityTypes",
        ("Tasks", "TaskStatus"): "taskStatuses",
        ("DetectedConflicts", "ConflictType"): "operationalConflictTypes",
        ("DetectedConflicts", "Severity"): "operationalConflictSeverities",
        ("DetectedConflicts", "ConflictStatus"): "operationalConflictStatuses",
        ("OutreachLog", "Channel"): "outreachChannels",
        ("IntakeRequests", "RequestType"): "intakeRequestTypes",
        ("IntakeRequests", "IntakeStatus"): "intakeStatuses",
        ("SyncChanges", "Operation"): "syncOperations",
        ("CalendarSyncQueue", "Operation"): "calendarQueueOperations",
        ("CalendarSyncQueue", "Status"): "calendarSyncStatuses",
    }
    for name, table in actual.items():
        rows = table.get("rows", [])
        columns = table.get("columns", [])
        for index, row in enumerate(rows, start=2):
            if not isinstance(row, dict):
                errors.append(f"{name} row {index}: not an object")
                continue
            for key, value in row.items():
                if key.endswith("JSON") and value not in (None, ""):
                    try: json.loads(value)
                    except (TypeError, json.JSONDecodeError): errors.append(f"{name} row {index}: invalid JSON in {key}")
                enum_name = enum_columns.get((name, key))
                if enum_name and value not in (None, "") and value not in enum_values[enum_name]:
                    errors.append(f"{name} row {index}: unknown {enum_name} value {key}={value}")
                if key in {"Active", "Verified", "IsPrimary", "WhatsAppEnabled", "OccurrenceOverride", "LocationPending", "CalendarProjectionRequired", "Enabled", "IsBlocking"} and value not in (None, "", True, False, "TRUE", "FALSE"):
                    errors.append(f"{name} row {index}: invalid boolean {key}={value}")
            for id_column in [column for column in columns if column.endswith("ID") and column not in {"RelatedEntityID", "SourceID", "SourceResponseID"}]:
                value = row.get(id_column)
                if value and id_column != "ChangeSeq" and not re.fullmatch(r"[0-9a-fA-F-]{8,}", str(value)):
                    errors.append(f"{name} row {index}: malformed {id_column}")

    for table_name, key_columns in {"Events": ["EventSeriesID", "OccurrenceKey"], "EventAssignments": ["EventID", "ColleagueID"], "IntakeRequests": ["SourceID", "SourceResponseID"], "PanchangamDates": ["GregorianDate", "Timezone", "SourceVersion"]}.items():
        active_rows = [row for row in actual.get(table_name, {}).get("rows", []) if not row.get("DeletedAt")]
        for key, count in Counter(tuple(row.get(column) for column in key_columns) for row in active_rows if all(row.get(column) for column in key_columns)).items():
            if count > 1: errors.append(f"active uniqueness violation: {table_name} {key}")

    for table_name, table in actual.items():
        id_columns = [column for column in table.get("columns", []) if column.endswith("ID") and column not in {"RelatedEntityID", "SourceID", "SourceResponseID", "ChangeSeq"}]
        active_rows = [row for row in table.get("rows", []) if not row.get("DeletedAt")]
        for id_column in id_columns:
            values = [row.get(id_column) for row in active_rows if row.get(id_column)]
            for value, count in Counter(values).items():
                if count > 1: errors.append(f"duplicate active ID: {table_name}.{id_column}={value}")

    foreign_keys = {
        ("ClientContacts", "ClientID"): ("Clients", "ClientID"),
        ("ClientImportantDates", "ClientID"): ("Clients", "ClientID"),
        ("Events", "ClientID"): ("Clients", "ClientID"),
        ("Events", "EventTypeID"): ("EventTypes", "EventTypeID"),
        ("EventAssignments", "EventID"): ("Events", "EventID"),
        ("EventAssignments", "ColleagueID"): ("Colleagues", "ColleagueID"),
        ("Tasks", "AssignedUserID"): ("Users", "UserID"),
    }
    for (child_table, child_column), (parent_table, parent_column) in foreign_keys.items():
        parent_values = {row.get(parent_column) for row in actual.get(parent_table, {}).get("rows", []) if not row.get("DeletedAt")}
        for row in actual.get(child_table, {}).get("rows", []):
            value = row.get(child_column)
            if value and value not in parent_values:
                errors.append(f"foreign-key violation: {child_table}.{child_column}={value} missing in {parent_table}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    errors = verify(json.loads(args.input.read_text()))
    if errors:
        print("schema verification: FAILED")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print("schema verification: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
