#!/usr/bin/env python3
"""Create and remove one marker event in a dedicated Google Calendar."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="perform the external Calendar smoke test")
    args = parser.parse_args()
    if not args.live:
        print("NOT YET VERIFIED: rerun with --live after configuring ADC and a dedicated test Calendar.")
        return 0
    calendar_id = os.environ.get("SMOKE_TEST_CALENDAR_ID")
    if not calendar_id:
        raise SystemExit("SMOKE_TEST_CALENDAR_ID is required for --live")
    from app.google_clients import build_calendar_service

    start = datetime.now(timezone.utc) + timedelta(minutes=5)
    end = start + timedelta(minutes=5)
    service = build_calendar_service()
    created = service.events().insert(
        calendarId=calendar_id,
        body={
            "summary": "Vadhiyar Calendar integration smoke marker",
            "description": "Fictional temporary marker created by the Phase 0B smoke test.",
            "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
        },
    ).execute()
    event_id = created.get("id")
    if not event_id:
        raise SystemExit("Calendar smoke verification failed: insert returned no event ID")
    try:
        service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
    except Exception as error:
        raise SystemExit("Calendar smoke verification failed: marker event cleanup failed; inspect the dedicated calendar") from error
    print(f"PROVEN: Calendar create/delete smoke completed for dedicated calendar {calendar_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
