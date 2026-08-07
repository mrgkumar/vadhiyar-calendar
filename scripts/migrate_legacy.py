#!/usr/bin/env python3
"""Preview/apply a fictional legacy JSON export through the safe migration seam."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.auth.models import ApplicationUser  # noqa: E402
from app.migration.service import LegacyMigrationService  # noqa: E402
from app.models.enums import Role  # noqa: E402
from app.repositories.transactional import TransactionalInMemorySheetsRepository  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Explicitly write valid records and quarantine incomplete ones")
    args = parser.parse_args()
    source = json.loads(args.input.read_text())
    service = LegacyMigrationService(TransactionalInMemorySheetsRepository())
    user = ApplicationUser(user_id=uuid4(), google_subject="migration", email="migration@example.test", display_name="Migration Operator", role=Role.ADMIN)
    result = service.apply(user, source, request_id=uuid4()) if args.apply else service.preview(source)
    args.output.write_text(result.model_dump_json(indent=2) + "\n")
    print(f"migration {'APPLIED' if args.apply else 'PREVIEW'}: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
