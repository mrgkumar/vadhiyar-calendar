#!/usr/bin/env python3
"""Process due Calendar projection work from the backend service identity.

The command is deliberately inert without ``--live``. It must run in a
backend environment with ``VADHIYAR_RUNTIME_MODE=google`` and ADC configured;
it never selects the local in-memory repository.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="process the configured authoritative queue")
    args = parser.parse_args()
    if not args.live:
        print("NOT YET VERIFIED: rerun with --live after configuring ADC, Sheets, and a dedicated Calendar.")
        return 0
    if os.getenv("VADHIYAR_RUNTIME_MODE", "").lower() != "google":
        raise SystemExit("VADHIYAR_RUNTIME_MODE=google is required for the live worker")

    from app.auth.models import ApplicationUser
    from app.config import get_settings
    from app.models.enums import Role
    from app.runtime import compose_google_calendar_processor, get_runtime_repository

    settings = get_settings()
    repository = get_runtime_repository()
    if repository is None:
        raise SystemExit("authoritative Google Sheets repository is unavailable")
    processor = compose_google_calendar_processor(settings, repository=repository)
    worker = ApplicationUser(
        user_id=uuid5(NAMESPACE_URL, "vadhiyar/calendar-projection-worker"),
        google_subject="calendar-projection-worker",
        email="calendar-projection-worker@invalid.local",
        display_name="Calendar projection worker",
        role=Role.ADMIN,
    )
    print(json.dumps(processor.process_due(worker), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
