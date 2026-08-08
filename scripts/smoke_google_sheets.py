#!/usr/bin/env python3
"""Read/write verification for a dedicated Google Sheets test workbook.

Default execution is intentionally non-invasive. Run with ``--live`` only
after ADC, the Sheets API, and a dedicated test workbook are configured.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="perform the external write/read smoke test")
    args = parser.parse_args()
    if not args.live:
        print("NOT YET VERIFIED: rerun with --live after configuring ADC and a dedicated test workbook.")
        return 0
    from app.google_clients import build_sheets_service
    from app.repositories.google_sheets import GoogleSheetsRepository

    spreadsheet_id = os.environ.get("SMOKE_TEST_SPREADSHEET_ID")
    if not spreadsheet_id:
        raise SystemExit("SMOKE_TEST_SPREADSHEET_ID is required for --live")
    operational_id = os.environ.get("OPERATIONAL_SPREADSHEET_ID", "")
    if operational_id and spreadsheet_id == operational_id:
        raise SystemExit("SMOKE_TEST_SPREADSHEET_ID must not equal OPERATIONAL_SPREADSHEET_ID")
    service = build_sheets_service()
    repo = GoogleSheetsRepository(spreadsheet_id, service)
    repo.verify_workbook()
    key = f"SMOKE_TEST_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()
    repo.append_rows("SystemState", [{"Key": key, "Value": "vadhiyar-repository-smoke", "UpdatedAt": now}])
    rows = repo.list_rows("SystemState")
    if not any(row.get("Key") == key and row.get("Value") == "vadhiyar-repository-smoke" for row in rows):
        raise SystemExit("Sheets smoke verification failed: appended marker was not readable")
    print(f"PROVEN: Sheets read/write smoke completed for dedicated workbook {spreadsheet_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
