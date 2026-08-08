#!/usr/bin/env python3
"""Verify stored event projections agree with canonical domain derivation."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SCRIPTS = ROOT / "scripts"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from app.domain.state import derive_coverage, derive_readiness  # noqa: E402
from app.services.events import EventService  # noqa: E402
from verify_sheets import verify as verify_schema  # noqa: E402


class ExportRepository:
    """Minimal read-only adapter for the existing event state mapper."""

    def __init__(self, workbook: dict[str, Any]) -> None:
        self.workbook = workbook

    def list_rows(self, table_name: str) -> list[dict[str, Any]]:
        return list(self.workbook.get("worksheets", {}).get(table_name, {}).get("rows", []))


def _active(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if not row.get("DeletedAt")]


def verify_consistency(payload: dict[str, Any], *, now: datetime | None = None) -> list[str]:
    """Return structural and derived-state errors without writing to the source."""
    # This checker intentionally accepts minimal event-focused fixtures and
    # validates derived state, not authoritative workbook completeness. The
    # standalone verifier and repository adapters retain strict row validation.
    errors = verify_schema(payload, strict_rows=False)
    if errors:
        return errors
    check_now = now or datetime.now(UTC)
    if check_now.tzinfo is None:
        raise ValueError("now must include a timezone")
    repository = ExportRepository(payload)
    service = EventService(repository)
    assignments = _active(repository.list_rows("EventAssignments"))
    for row_number, row in enumerate(_active(repository.list_rows("Events")), start=2):
        event_id = row.get("EventID")
        try:
            state = service._state_from_row(row, assignments_override=assignments)
            coverage = derive_coverage(state)
            readiness = derive_readiness(state, now=check_now)
        except (TypeError, ValueError, KeyError) as error:
            errors.append(f"Events row {row_number} ({event_id}): cannot derive state: {error}")
            continue
        stored_coverage = row.get("AssistantCoverageStatus")
        if stored_coverage != coverage.status.value:
            errors.append(f"Events row {row_number} ({event_id}): AssistantCoverageStatus stored={stored_coverage!r} derived={coverage.status.value!r}")
        stored_readiness = row.get("ReadinessStatus")
        if stored_readiness != readiness.status.value:
            errors.append(f"Events row {row_number} ({event_id}): ReadinessStatus stored={stored_readiness!r} derived={readiness.status.value!r}")
        stored_reason_value = row.get("ReadinessReasonJSON")
        try:
            stored_reasons = json.loads(stored_reason_value) if isinstance(stored_reason_value, str) else stored_reason_value
        except (TypeError, json.JSONDecodeError) as error:
            errors.append(f"Events row {row_number} ({event_id}): invalid ReadinessReasonJSON: {error}")
            continue
        expected_reasons = [{"code": reason.code, "explanation": reason.explanation} for reason in readiness.reasons]
        if stored_reasons != expected_reasons:
            errors.append(f"Events row {row_number} ({event_id}): ReadinessReasonJSON does not match derived reasons")
        if readiness.status.value != "READY" and not expected_reasons:
            errors.append(f"Events row {row_number} ({event_id}): non-ready state has no derived reason")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify workbook schema and derived event state")
    parser.add_argument("--input", type=Path, required=True, help="credential-free workbook JSON export")
    parser.add_argument("--now", type=datetime.fromisoformat, help="fixed timezone-aware ISO timestamp for task derivation")
    args = parser.parse_args()
    try:
        errors = verify_consistency(json.loads(args.input.read_text()), now=args.now)
    except ValueError as error:
        print(f"consistency verification: FAILED\n- {error}")
        return 1
    if errors:
        print("consistency verification: FAILED")
        print("\n".join(f"- {error}" for error in errors))
        return 1
    print("consistency verification: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
