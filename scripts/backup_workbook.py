#!/usr/bin/env python3
"""Create a validated, content-addressed backup of a workbook export.

This credential-free utility operates on the JSON workbook export format used
by ``verify_sheets.py``. It does not access or mutate Google Sheets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from verify_sheets import verify  # noqa: E402

BACKUP_FORMAT = "vadhiyar-workbook-backup-v1"


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def create_backup(workbook: dict[str, Any]) -> dict[str, Any]:
    errors = verify(workbook)
    if errors:
        raise ValueError("workbook failed schema verification: " + "; ".join(errors))
    digest = hashlib.sha256(canonical_json(workbook)).hexdigest()
    return {"format": BACKUP_FORMAT, "createdAt": datetime.now(UTC).isoformat(), "sha256": digest, "workbook": workbook}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite existing backup: {args.output}; use --force explicitly")
    try:
        backup = create_backup(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as error:
        raise SystemExit(f"backup failed: {error}") from error
    args.output.write_text(json.dumps(backup, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"backup: OK ({backup['sha256']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
