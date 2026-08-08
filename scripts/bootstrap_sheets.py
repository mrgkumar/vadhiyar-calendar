#!/usr/bin/env python3
"""Plan or explicitly apply the canonical operational Sheets schema."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _column_name(number: int) -> str:
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def existing_header(name: str, values: list[list[Any]]) -> list[str]:
    """Read a header safely; reject data hidden below an empty first row."""
    header = list(values[0]) if values else []
    if not header and any(any(str(cell).strip() for cell in row) for row in values[1:]):
        raise ValueError(f"existing worksheet has data but no header: {name}")
    return header


def build_bootstrap_plan(schema: dict[str, list[str]], existing_titles: set[str], existing_headers: dict[str, list[str]]) -> dict[str, Any]:
    """Return writes needed to reach the exact schema without overwriting data."""
    add_sheets = [
        {"addSheet": {"properties": {"title": name}}}
        for name in schema
        if name not in existing_titles
    ]
    header_updates: list[dict[str, Any]] = []
    for name, columns in schema.items():
        if name in existing_titles:
            current = existing_headers.get(name, [])
            if current and current != columns:
                raise ValueError(f"existing worksheet has header drift: {name}")
            if current:
                continue
        header_updates.append({"sheet": name, "range": f"A1:{_column_name(len(columns))}1", "values": [columns]})
    return {"addSheets": add_sheets, "headerUpdates": header_updates}


def credential_free_workbook(schema: dict[str, list[str]]) -> dict[str, Any]:
    """Build the same seeded workbook shape used by an explicit apply."""
    sys.path.insert(0, str(ROOT / "backend"))
    from app.bootstrap.defaults import default_seed_rows

    workbook = {"worksheets": {name: {"columns": columns, "rows": []} for name, columns in schema.items()}}
    seeds = default_seed_rows({name: [] for name in ("SystemState", "EventTypes", "ConflictRules")}, dataset_generation="bootstrap-plan")
    for sheet_name, rows in seeds.items():
        workbook["worksheets"][sheet_name]["rows"].extend(rows)
    return workbook


def apply_bootstrap(spreadsheet_id: str) -> tuple[int, int, int]:
    """Create missing worksheets and blank headers using ADC-backed Sheets."""
    sys.path.insert(0, str(ROOT / "backend"))
    from app.google_clients import build_sheets_service
    from app.bootstrap.defaults import default_seed_rows
    from app.repositories.google_sheets import GoogleSheetsRepository

    service = build_sheets_service()
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    metadata = service.spreadsheets().get(
        spreadsheetId=spreadsheet_id,
        fields="sheets(properties(title))",
    ).execute()
    existing_titles = {str(item["properties"]["title"]) for item in metadata.get("sheets", [])}
    existing_headers: dict[str, list[str]] = {}
    for name in existing_titles & set(schema):
        values = service.spreadsheets().values().get(spreadsheetId=spreadsheet_id, range=f"'{name}'!A:ZZ").execute().get("values", [])
        existing_headers[name] = existing_header(name, values)
    plan = build_bootstrap_plan(schema, existing_titles, existing_headers)
    if plan["addSheets"]:
        service.spreadsheets().batchUpdate(spreadsheetId=spreadsheet_id, body={"requests": plan["addSheets"]}).execute()
    for update in plan["headerUpdates"]:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{update['sheet']}'!{update['range']}",
            valueInputOption="RAW",
            body={"values": update["values"]},
        ).execute()
    repository = GoogleSheetsRepository(spreadsheet_id, service)
    existing_rows = {name: repository.list_rows(name) for name in ("SystemState", "EventTypes", "ConflictRules")}
    seeds = default_seed_rows(existing_rows)
    seeded = 0
    for sheet_name, rows in seeds.items():
        if rows:
            repository.append_rows(sheet_name, rows)
            seeded += len(rows)
    return len(plan["addSheets"]), len(plan["headerUpdates"]), seeded


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, help="Write a credential-free workbook plan")
    parser.add_argument("--apply", action="store_true", help="Apply missing worksheets/headers through ADC")
    parser.add_argument("--spreadsheet-id", default=os.environ.get("OPERATIONAL_SPREADSHEET_ID"))
    args = parser.parse_args()
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())
    if args.apply:
        if not args.spreadsheet_id:
            raise SystemExit("--spreadsheet-id or OPERATIONAL_SPREADSHEET_ID is required with --apply")
        added, updated, seeded = apply_bootstrap(args.spreadsheet_id)
        print(f"Sheets bootstrap applied: {added} worksheets created, {updated} header rows initialized, {seeded} defaults seeded")
        return 0
    if not args.output:
        raise SystemExit("--output is required unless --apply is used")
    args.output.write_text(json.dumps(credential_free_workbook(schema["worksheets"]), indent=2) + "\n")
    print(f"wrote credential-free bootstrap plan to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
