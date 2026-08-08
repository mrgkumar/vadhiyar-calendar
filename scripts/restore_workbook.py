#!/usr/bin/env python3
"""Validate and explicitly restore a credential-free workbook backup.

Without ``--apply`` this command performs a zero-write preview. The output is
still a JSON export, never a direct Google Sheets mutation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backup_workbook import BACKUP_FORMAT, canonical_json  # noqa: E402
from verify_sheets import verify  # noqa: E402


def validate_backup(backup: dict[str, Any]) -> dict[str, Any]:
    if backup.get("format") != BACKUP_FORMAT:
        raise ValueError("unsupported workbook backup format")
    workbook = backup.get("workbook")
    if not isinstance(workbook, dict):
        raise ValueError("backup workbook payload is missing")
    expected = str(backup.get("sha256", ""))
    actual = hashlib.sha256(canonical_json(workbook)).hexdigest()
    if expected != actual:
        raise ValueError("backup checksum does not match workbook payload")
    errors = verify(workbook)
    if errors:
        raise ValueError("backup failed schema verification: " + "; ".join(errors))
    return workbook


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="write the validated export to --output")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.apply and args.output.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite existing restore target: {args.output}; use --force explicitly")
    try:
        backup = json.loads(args.input.read_text(encoding="utf-8"))
        workbook = validate_backup(backup)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
        raise SystemExit(f"restore validation failed: {error}") from error
    rows = sum(len(table.get("rows", [])) for table in workbook["worksheets"].values())
    if not args.apply:
        print(f"restore preview: OK ({len(workbook['worksheets'])} worksheets, {rows} rows); no writes performed")
        return 0
    args.output.write_text(json.dumps(workbook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"restore: OK ({len(workbook['worksheets'])} worksheets, {rows} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
