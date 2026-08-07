#!/usr/bin/env python3
"""Verify a credential-free migration report against a workbook export.

This validates the workbook structure/data and checks that the applied counts
reported by the migration are present. It does not access Google Sheets.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "scripts"))

from verify_sheets import verify  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    workbook = json.loads(args.workbook.read_text())
    report = json.loads(args.report.read_text())
    errors = verify(workbook)
    worksheets = workbook.get("worksheets", {})
    expected = {
        "clients_written": "Clients",
        "colleagues_written": "Colleagues",
        "events_written": "Events",
        "series_written": "EventSeries",
        "intake_rows_written": "IntakeRequests",
    }
    for report_key, sheet_name in expected.items():
        count = int(report.get(report_key, 0))
        actual = sum(1 for row in worksheets.get(sheet_name, {}).get("rows", []) if not row.get("DeletedAt"))
        if actual < count:
            errors.append(f"migration count exceeds active rows: {report_key}={count}, {sheet_name}={actual}")
    if errors:
        print("migration verification: FAILED")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print("migration verification: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
