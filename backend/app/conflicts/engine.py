from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator

from app.models.enums import (
    AssignmentStatus,
    OperationalConflictSeverity,
    OperationalConflictStatus,
    OperationalConflictType,
)


class ConflictRule(BaseModel):
    rule_id: UUID
    conflict_type: OperationalConflictType
    enabled: bool = True
    threshold_minutes: int = Field(default=0, ge=0)
    severity: OperationalConflictSeverity = OperationalConflictSeverity.WARNING
    version: int = Field(default=1, ge=1)


class ScheduledEvent(BaseModel):
    event_id: UUID
    title: str
    start_at: datetime
    end_at: datetime
    lead_colleague_id: UUID | None = None
    assignments: dict[UUID, AssignmentStatus] = Field(default_factory=dict)
    coverage_required: bool = False

    @model_validator(mode="after")
    def validate_interval(self) -> "ScheduledEvent":
        if self.end_at <= self.start_at:
            raise ValueError("event end must be after event start")
        return self


class DetectedConflict(BaseModel):
    conflict_id: UUID = Field(default_factory=uuid4)
    fingerprint: str
    event_id: UUID
    related_event_id: UUID | None = None
    colleague_id: UUID | None = None
    conflict_type: OperationalConflictType
    severity: OperationalConflictSeverity
    reason_code: str
    reason_text: str
    suggested_action: str
    conflict_status: OperationalConflictStatus = OperationalConflictStatus.OPEN
    detected_at: datetime
    last_calculated_at: datetime
    rule_id: UUID
    rule_version: int
    resolved_at: datetime | None = None
    version: int = Field(default=1, ge=1)


class ConflictVersionError(ValueError):
    """Domain record version mismatch; distinct from an operational warning."""


class OperationalRiskEngine:
    """Deterministically materializes operational warnings from scheduled data.

    This engine has no network or persistence dependency. A repository/service can
    persist its returned records and invoke ``replace_records`` after a transaction.
    """

    def __init__(self, records: list[DetectedConflict] | None = None) -> None:
        self._records: dict[str, DetectedConflict] = {
            record.fingerprint: record for record in records or []
        }

    @property
    def records(self) -> list[DetectedConflict]:
        return sorted(self._records.values(), key=lambda record: record.fingerprint)

    def recalculate(
        self,
        events: list[ScheduledEvent],
        rules: list[ConflictRule],
        *,
        now: datetime | None = None,
    ) -> list[DetectedConflict]:
        calculated_at = (now or datetime.now(UTC)).astimezone(UTC)
        active_rules = {rule.conflict_type: rule for rule in rules if rule.enabled}
        found: dict[str, DetectedConflict] = {}
        ordered = sorted(events, key=lambda event: str(event.event_id))

        for event in ordered:
            rule = active_rules.get(OperationalConflictType.COVERAGE_GAP)
            if rule and event.coverage_required and not self._has_confirmed_coverage(event):
                self._add(found, self._make_coverage(event, rule, calculated_at))

        for index, left in enumerate(ordered):
            for right in ordered[index + 1 :]:
                if not self._overlap(left, right) and not self._within_buffer(left, right, active_rules):
                    continue
                shared = self._shared_assigned_colleagues(left, right)
                overlap_rule = active_rules.get(OperationalConflictType.ASSIGNMENT_OVERLAP)
                if overlap_rule and self._overlap(left, right):
                    for colleague_id in shared:
                        self._add(found, self._make_pair(
                            left, right, colleague_id, OperationalConflictType.ASSIGNMENT_OVERLAP,
                            overlap_rule, calculated_at,
                            "ASSIGNMENT_OVERLAP",
                            f"{self._label(left)} and {self._label(right)} overlap for the assigned colleague.",
                            "Review the assignment or event times.",
                        ))

                lead_rule = active_rules.get(OperationalConflictType.LEAD_OVERLAP)
                if lead_rule and self._overlap(left, right) and left.lead_colleague_id is not None:
                    if left.lead_colleague_id == right.lead_colleague_id:
                        self._add(found, self._make_pair(
                            left, right, left.lead_colleague_id, OperationalConflictType.LEAD_OVERLAP,
                            lead_rule, calculated_at,
                            "LEAD_OVERLAP",
                            f"The lead is scheduled for overlapping events: {self._label(left)} and {self._label(right)}.",
                            "Review the lead assignment or event times.",
                        ))

                buffer_rule = active_rules.get(OperationalConflictType.TIME_BUFFER)
                if buffer_rule and not self._overlap(left, right):
                    gap = self._gap_minutes(left, right)
                    if gap < buffer_rule.threshold_minutes:
                        for colleague_id in self._shared_people(left, right):
                            self._add(found, self._make_pair(
                                left, right, colleague_id, OperationalConflictType.TIME_BUFFER,
                                buffer_rule, calculated_at,
                                "TIME_BUFFER",
                                f"Only {gap:g} minutes separate {self._label(left)} and {self._label(right)} for the same person.",
                                "Review travel and preparation time.",
                            ))

        self._close_missing(found, calculated_at)
        self._records.update(found)
        return self.records

    def update_status(
        self,
        fingerprint: str,
        status: OperationalConflictStatus,
        *,
        expected_version: int,
        now: datetime | None = None,
    ) -> DetectedConflict:
        record = self._records[fingerprint]
        if record.version != expected_version:
            raise ConflictVersionError("operational conflict record version mismatch")
        updated = record.model_copy(update={
            "conflict_status": status,
            "resolved_at": (now or datetime.now(UTC)).astimezone(UTC)
            if status == OperationalConflictStatus.RESOLVED else record.resolved_at,
            "version": record.version + 1,
        })
        self._records[fingerprint] = updated
        return updated

    @staticmethod
    def _has_confirmed_coverage(event: ScheduledEvent) -> bool:
        return any(status in {AssignmentStatus.CONFIRMED, AssignmentStatus.COMPLETED}
                   for status in event.assignments.values())

    @staticmethod
    def _overlap(left: ScheduledEvent, right: ScheduledEvent) -> bool:
        return left.start_at < right.end_at and right.start_at < left.end_at

    @staticmethod
    def _gap_minutes(left: ScheduledEvent, right: ScheduledEvent) -> float:
        if left.end_at <= right.start_at:
            return (right.start_at - left.end_at).total_seconds() / 60
        return (left.start_at - right.end_at).total_seconds() / 60

    @classmethod
    def _within_buffer(cls, left: ScheduledEvent, right: ScheduledEvent, rules: dict[OperationalConflictType, ConflictRule]) -> bool:
        rule = rules.get(OperationalConflictType.TIME_BUFFER)
        return bool(rule and not cls._overlap(left, right) and cls._gap_minutes(left, right) < rule.threshold_minutes)

    @staticmethod
    def _shared_assigned_colleagues(left: ScheduledEvent, right: ScheduledEvent) -> set[UUID]:
        return {person for person in left.assignments.keys() & right.assignments.keys()
                if left.assignments[person] != AssignmentStatus.UNAVAILABLE
                and right.assignments[person] != AssignmentStatus.UNAVAILABLE}

    @staticmethod
    def _shared_people(left: ScheduledEvent, right: ScheduledEvent) -> set[UUID]:
        return OperationalRiskEngine._shared_assigned_colleagues(left, right) | (
            {left.lead_colleague_id} if left.lead_colleague_id and left.lead_colleague_id == right.lead_colleague_id else set()
        )

    @staticmethod
    def _label(event: ScheduledEvent) -> str:
        return event.title or str(event.event_id)

    @staticmethod
    def _fingerprint(kind: OperationalConflictType, event_id: UUID, related: UUID | None, colleague: UUID | None) -> str:
        event_parts = sorted([str(event_id), str(related)]) if related else [str(event_id)]
        parts = [kind.value, *event_parts, str(colleague or "")]
        return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()

    def _make_coverage(self, event: ScheduledEvent, rule: ConflictRule, now: datetime) -> DetectedConflict:
        return DetectedConflict(
            fingerprint=self._fingerprint(OperationalConflictType.COVERAGE_GAP, event.event_id, None, None),
            event_id=event.event_id, conflict_type=OperationalConflictType.COVERAGE_GAP,
            severity=rule.severity, reason_code="COVERAGE_GAP",
            reason_text=f"{self._label(event)} requires assistant coverage but has no confirmed assistant.",
            suggested_action="Assign an assistant and request confirmation.", detected_at=now,
            last_calculated_at=now, rule_id=rule.rule_id, rule_version=rule.version,
        )

    def _make_pair(self, left: ScheduledEvent, right: ScheduledEvent, colleague: UUID | None,
                   kind: OperationalConflictType, rule: ConflictRule, now: datetime,
                   reason_code: str, reason_text: str, suggested_action: str) -> DetectedConflict:
        first, second = sorted([left.event_id, right.event_id], key=str)
        return DetectedConflict(
            fingerprint=self._fingerprint(kind, first, second, colleague), event_id=first,
            related_event_id=second, colleague_id=colleague, conflict_type=kind,
            severity=rule.severity, reason_code=reason_code, reason_text=reason_text,
            suggested_action=suggested_action, detected_at=now, last_calculated_at=now,
            rule_id=rule.rule_id, rule_version=rule.version,
        )

    @staticmethod
    def _add(found: dict[str, DetectedConflict], record: DetectedConflict) -> None:
        found[record.fingerprint] = record

    def _close_missing(self, found: dict[str, DetectedConflict], now: datetime) -> None:
        for fingerprint, record in self._records.items():
            if fingerprint in found or record.conflict_status in {
                OperationalConflictStatus.RESOLVED, OperationalConflictStatus.DISMISSED,
            }:
                continue
            found[fingerprint] = record.model_copy(update={
                "conflict_status": OperationalConflictStatus.RESOLVED,
                "last_calculated_at": now, "resolved_at": now, "version": record.version + 1,
            })
