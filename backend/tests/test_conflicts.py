from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.conflicts.engine import ConflictRule, ConflictVersionError, OperationalRiskEngine, ScheduledEvent
from app.models.enums import AssignmentStatus, OperationalConflictSeverity, OperationalConflictStatus, OperationalConflictType


def rule(kind: OperationalConflictType, threshold: int = 0) -> ConflictRule:
    return ConflictRule(rule_id=uuid4(), conflict_type=kind, threshold_minutes=threshold,
                        severity=OperationalConflictSeverity.WARNING)


def event(start: datetime, minutes: int, title: str, colleague=None, *, coverage=False) -> ScheduledEvent:
    return ScheduledEvent(event_id=uuid4(), title=title, start_at=start,
                          end_at=start + timedelta(minutes=minutes),
                          assignments={colleague: AssignmentStatus.CONFIRMED} if colleague else {},
                          coverage_required=coverage)


def test_overlap_is_explainable_and_idempotently_deduplicated() -> None:
    person, start = uuid4(), datetime(2026, 8, 7, 9, tzinfo=UTC)
    first, second = event(start, 60, "Morning ceremony", person), event(start + timedelta(minutes=30), 60, "Second ceremony", person)
    engine = OperationalRiskEngine()
    rules = [rule(OperationalConflictType.ASSIGNMENT_OVERLAP)]

    first_run = engine.recalculate([first, second], rules, now=start)
    second_run = engine.recalculate([first, second], rules, now=start + timedelta(minutes=1))

    assert len(first_run) == len(second_run) == 1
    assert first_run[0].reason_code == "ASSIGNMENT_OVERLAP"
    assert "overlap" in first_run[0].reason_text


def test_coverage_gap_and_status_version_are_separate_from_http_conflict() -> None:
    start, ceremony = datetime(2026, 8, 7, 9, tzinfo=UTC), event(datetime(2026, 8, 7, 9, tzinfo=UTC), 60, "Needs assistant", coverage=True)
    engine = OperationalRiskEngine()
    records = engine.recalculate([ceremony], [rule(OperationalConflictType.COVERAGE_GAP)], now=start)
    updated = engine.update_status(records[0].fingerprint, OperationalConflictStatus.ACKNOWLEDGED, expected_version=1, now=start)
    assert updated.conflict_status == OperationalConflictStatus.ACKNOWLEDGED
    with pytest.raises(ConflictVersionError):
        engine.update_status(updated.fingerprint, OperationalConflictStatus.RESOLVED, expected_version=1)


def test_missing_warning_is_resolved_but_dismissed_state_is_preserved() -> None:
    person, start = uuid4(), datetime(2026, 8, 7, 9, tzinfo=UTC)
    first, second = event(start, 60, "One", person), event(start + timedelta(minutes=30), 60, "Two", person)
    engine = OperationalRiskEngine()
    records = engine.recalculate([first, second], [rule(OperationalConflictType.ASSIGNMENT_OVERLAP)], now=start)
    dismissed = engine.update_status(records[0].fingerprint, OperationalConflictStatus.DISMISSED, expected_version=1, now=start)
    recalculated = engine.recalculate([first], [rule(OperationalConflictType.ASSIGNMENT_OVERLAP)], now=start + timedelta(hours=1))
    assert recalculated[0].conflict_status == OperationalConflictStatus.DISMISSED
    assert dismissed.fingerprint == recalculated[0].fingerprint
