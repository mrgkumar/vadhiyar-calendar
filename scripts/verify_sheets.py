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
    enum_lookup = {value for values in enum_values.values() for value in values if isinstance(value, str)}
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
                if key in {"Role", "LifecycleStatus", "ClientConfirmationStatus", "AssignmentStatus", "TaskStatus", "ConflictType", "ConflictStatus", "SeriesHealthStatus", "RecurrenceMode", "Operation"} and value not in (None, "") and value not in enum_lookup:
                    errors.append(f"{name} row {index}: unknown enum {key}={value}")
            for id_column in [column for column in columns if column.endswith("ID") and column not in {"RelatedEntityID"}]:
                value = row.get(id_column)
                if value and id_column != "ChangeSeq" and not re.fullmatch(r"[0-9a-fA-F-]{8,}", str(value)):
                    errors.append(f"{name} row {index}: malformed {id_column}")

    for table_name, key_columns in {"Events": ["EventID", "OccurrenceKey"], "EventAssignments": ["EventID", "ColleagueID"], "IntakeRequests": ["SourceID", "SourceResponseID"]}.items():
        for key, count in Counter(tuple(row.get(column) for column in key_columns) for row in actual.get(table_name, {}).get("rows", []) if all(row.get(column) for column in key_columns)).items():
            if count > 1: errors.append(f"active uniqueness violation: {table_name} {key}")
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
