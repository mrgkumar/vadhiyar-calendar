from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
from uuid import uuid4

import yaml

from scripts.verify_consistency import verify_consistency

NOW = datetime(2026, 8, 8, 10, 0, tzinfo=UTC)


def workbook_with_event(*, readiness: str = "READY", reasons: list[dict[str, str]] | None = None, coverage: str = "NOT_REQUIRED") -> dict:
    schema = yaml.safe_load((Path(__file__).parents[2] / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    workbook = {"worksheets": {name: {"columns": columns, "rows": []} for name, columns in schema.items()}}
    client_id, event_id = str(uuid4()), str(uuid4())
    workbook["worksheets"]["Clients"]["rows"].append({"ClientID": client_id, "RecordState": "ACTIVE"})
    workbook["worksheets"]["Events"]["rows"].append({
        "EventID": event_id, "EventSeriesID": None, "OccurrenceKey": None, "OccurrenceSource": "MANUAL",
        "OccurrenceOverride": False, "GeneratedFromSeriesVersion": None, "ClientID": client_id, "EventTypeID": None,
        "Title": "Fictional ceremony", "StartDateTimeUTC": NOW.isoformat(), "EndDateTimeUTC": (NOW + timedelta(hours=1)).isoformat(),
        "Timezone": "Asia/Kolkata", "Location": "Fictional venue", "LocationPending": False, "MapsURL": None,
        "LifecycleStatus": "CONFIRMED", "ClientConfirmationStatus": "CONFIRMED", "AssistantCoverageStatus": coverage,
        "CoverageRequired": False, "ReadinessStatus": readiness, "ReadinessReasonJSON": json.dumps(reasons if reasons is not None else []),
        "LastOperationalCalculatedAt": None, "Requirements": None, "AssistantVisibleNotes": None, "InternalNotes": None,
        "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": "NOT_REQUIRED", "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    })
    return workbook


def test_consistency_accepts_canonical_derived_state() -> None:
    assert verify_consistency(workbook_with_event(), now=NOW) == []


def test_consistency_reports_stale_derived_fields() -> None:
    errors = verify_consistency(workbook_with_event(readiness="AT_RISK", reasons=[{"code": "OLD", "explanation": "Old reason"}], coverage="CONFIRMED"), now=NOW)
    assert any("AssistantCoverageStatus" in error for error in errors)
    assert any("ReadinessStatus" in error for error in errors)
    assert any("ReadinessReasonJSON" in error for error in errors)


def test_consistency_uses_fixed_now_for_overdue_blocking_tasks() -> None:
    workbook = workbook_with_event(readiness="AT_RISK", reasons=[{"code": "OVERDUE_BLOCKING_TASK", "explanation": "Blocking task 'Confirm access' is overdue."}])
    event_id = workbook["worksheets"]["Events"]["rows"][0]["EventID"]
    workbook["worksheets"]["Tasks"]["rows"].append({
        "TaskID": str(uuid4()), "RelatedEntityType": "EVENT", "RelatedEntityID": event_id, "Title": "Confirm access",
        "DueAtUTC": (NOW - timedelta(minutes=1)).isoformat(), "Timezone": "Asia/Kolkata", "AssignedUserID": None,
        "TaskStatus": "OPEN", "IsBlocking": True, "WaitingOn": None, "Note": None, "Version": 1,
        "CreatedAt": "", "CreatedBy": "fixture", "UpdatedAt": "", "UpdatedBy": "fixture", "DeletedAt": None,
    })
    assert verify_consistency(workbook, now=NOW) == []
