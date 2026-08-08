from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.conflicts.engine import ConflictRule, DetectedConflict, OperationalRiskEngine, ScheduledEvent
from app.domain.state import derive_coverage, derive_readiness
from app.models.enums import (AssignmentStatus, OperationalConflictSeverity, OperationalConflictStatus,
                              OperationalConflictType, Role)
from app.repositories.transactional import MutationRequest
from app.services.events import EventService


class ConflictRepository(Protocol):
    def list_rows(self, sheet_name: str) -> list[dict[str, Any]]: ...
    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None: ...
    def apply(self, request: MutationRequest, *, now: datetime | None = None): ...
    def apply_batch(self, requests: list[MutationRequest], *, now: datetime | None = None): ...
    def get_processed(self, request_id: UUID): ...


class ConflictMutationResult(BaseModel):
    conflict_id: UUID
    version: int
    conflict_status: OperationalConflictStatus
    replayed: bool = False


class ConflictNotFoundError(KeyError):
    pass


class ConflictService:
    def __init__(self, repository: ConflictRepository) -> None:
        self.repository = repository

    def list(self, user: ApplicationUser) -> list[dict[str, Any]]:
        rows = [row for row in self.repository.list_rows("DetectedConflicts") if not row.get("DeletedAt")]
        if user.role is Role.ADMIN:
            return rows
        allowed = {str(row.get("EventID")) for row in self.repository.list_rows("EventAssignments")
                   if str(row.get("ColleagueID")) == str(user.colleague_id) and not row.get("DeletedAt")}
        return [row for row in rows if str(row.get("EventID")) in allowed or str(row.get("RelatedEventID")) in allowed]

    def recalculate(self, user: ApplicationUser, *, request_id: UUID, now: datetime | None = None) -> dict[str, int]:
        self._require_admin(user)
        return self._recalculate(user, request_id=request_id, now=now)

    def recalculate_internal(self, user: ApplicationUser, *, request_id: UUID, now: datetime | None = None,
                             event_ids: set[UUID] | None = None) -> dict[str, int]:
        """Recalculate derived risks as part of an already-authorized mutation."""
        return self._recalculate(user, request_id=request_id, now=now, event_ids=event_ids)

    def _recalculate(self, user: ApplicationUser, *, request_id: UUID, now: datetime | None = None,
                     event_ids: set[UUID] | None = None) -> dict[str, int]:
        rules = [self._rule(row) for row in self.repository.list_rows("ConflictRules") if not row.get("DeletedAt")]
        events = [self._event(row) for row in self.repository.list_rows("Events") if not row.get("DeletedAt") and row.get("EndDateTimeUTC")]
        existing = [self._detected(row) for row in self.repository.list_rows("DetectedConflicts") if not row.get("DeletedAt")]
        engine = OperationalRiskEngine(existing)
        calculated = engine.recalculate(events, rules, now=now)
        materialized_event_ids: set[str] | None = None
        if event_ids is not None:
            materialized_event_ids = {str(event_id) for event_id in event_ids}
            # A pairwise warning belongs to both ceremonies. Include the
            # related ceremony so an assistant's assignment change does not
            # leave the other side of a newly-created/closed risk stale.
            for item in [*calculated, *existing]:
                involved = {str(item.event_id)} | ({str(item.related_event_id)} if item.related_event_id else set())
                if involved & materialized_event_ids:
                    materialized_event_ids.update(involved)
        event_state_ids = materialized_event_ids
        if event_state_ids is None:
            event_state_ids = set()
            for item in [*calculated, *existing]:
                event_state_ids.add(str(item.event_id))
                if item.related_event_id is not None:
                    event_state_ids.add(str(item.related_event_id))
        intent_fingerprint = self._recalculation_intent_fingerprint(rules, calculated)
        old_by_fingerprint = {item.fingerprint: item for item in existing}
        requests: list[MutationRequest] = []
        for item in calculated:
            involved = {str(item.event_id)} | ({str(item.related_event_id)} if item.related_event_id else set())
            if materialized_event_ids is not None and not involved & materialized_event_ids:
                continue
            record = self._record(item, user, now=now)
            prior = old_by_fingerprint.get(item.fingerprint)
            if prior is not None and prior.conflict_status is not OperationalConflictStatus.OPEN:
                record["ConflictStatus"] = prior.conflict_status.value
                record["ResolvedAt"] = prior.resolved_at.isoformat() if prior.resolved_at else None
            child_request_id = request_id if not requests else uuid5(NAMESPACE_URL, f"vadhiyar/conflict/{request_id}/{item.fingerprint}")
            if prior is None:
                requests.append(MutationRequest(request_id=child_request_id, user_id=user.user_id, user_email=user.email,
                    action="conflict.detect", entity_type="DetectedConflicts", entity_id=item.conflict_id,
                    operation="CREATE", record=record))
            else:
                record["ConflictID"] = str(prior.conflict_id)
                requests.append(MutationRequest(request_id=child_request_id, user_id=user.user_id, user_email=user.email,
                    action="conflict.recalculate", entity_type="DetectedConflicts", entity_id=prior.conflict_id,
                    operation="UPDATE", record={key: value for key, value in record.items() if key not in {"ConflictID", "Version", "CreatedAt", "CreatedBy"}},
                    expected_version=prior.version))
        if requests and requests[0].request_id == request_id:
            requests[0] = requests[0].model_copy(update={"idempotency_fingerprint_override": intent_fingerprint})
        # Conflict severity is a readiness input. Materialize the derived event
        # state in the same repository batch so a new critical risk cannot leave
        # an otherwise stale READY event behind.
        event_service = EventService(self.repository, conflict_service=object())
        calculated_by_event: dict[str, list[dict[str, Any]]] = {
            str(row["EventID"]): [] for row in self.repository.list_rows("Events")
            if not row.get("DeletedAt") and str(row.get("EventID")) in event_state_ids
        }
        for item in calculated:
            risk = self._record(item, user, now=now)
            for affected_id in {str(item.event_id), str(item.related_event_id) if item.related_event_id else None}:
                if affected_id is not None and affected_id in event_state_ids:
                    calculated_by_event.setdefault(affected_id, []).append(risk)
        for event_row in self.repository.list_rows("Events"):
            if event_row.get("DeletedAt") or str(event_row.get("EventID")) not in calculated_by_event:
                continue
            event_id = str(event_row["EventID"])
            state = event_service._state_from_row(event_row, operational_risks_override=calculated_by_event[event_id])
            coverage = derive_coverage(state)
            readiness = derive_readiness(state, now=now)
            reasons = [reason.model_dump() for reason in readiness.reasons]
            if (str(event_row.get("AssistantCoverageStatus")) == coverage.status.value
                    and str(event_row.get("ReadinessStatus")) == readiness.status.value
                    and event_row.get("ReadinessReasonJSON") == reasons):
                continue
            event_request_id = request_id if not requests else uuid5(NAMESPACE_URL, f"vadhiyar/conflict/{request_id}/event/{event_id}")
            requests.append(MutationRequest(request_id=event_request_id, user_id=user.user_id, user_email=user.email,
                action="conflict.recalculate_event", entity_type="Events", entity_id=UUID(event_id), operation="UPDATE",
                record={"AssistantCoverageStatus": coverage.status.value, "ReadinessStatus": readiness.status.value,
                       "ReadinessReasonJSON": reasons, "LastOperationalCalculatedAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat()},
                expected_version=int(event_row.get("Version", 1))))
        if requests:
            self.repository.apply_batch(requests, now=now)
        return {"evaluatedEvents": len(events), "activeConflicts": sum(1 for item in calculated if item.conflict_status is OperationalConflictStatus.OPEN),
                "materializedChanges": len(requests)}

    def update_status(self, user: ApplicationUser, conflict_id: UUID, status: OperationalConflictStatus,
                      *, expected_version: int, request_id: UUID, now: datetime | None = None) -> ConflictMutationResult:
        self._require_admin(user)
        row = self.repository.get_row("DetectedConflicts", conflict_id)
        if row is None or row.get("DeletedAt"):
            raise ConflictNotFoundError(conflict_id)
        result = self.repository.apply(MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email,
            action="conflict.status", entity_type="DetectedConflicts", entity_id=conflict_id, operation="UPDATE",
            record={"ConflictStatus": status.value, "ResolvedAt": (now or datetime.now(UTC)).astimezone(UTC).isoformat()
                    if status is OperationalConflictStatus.RESOLVED else row.get("ResolvedAt"), "ResolvedBy": str(user.user_id)},
            expected_version=expected_version), now=now)
        return ConflictMutationResult(conflict_id=conflict_id, version=result.version, conflict_status=status, replayed=result.replayed)

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate operational conflicts")

    def _event(self, row: dict[str, Any]) -> ScheduledEvent:
        assignments = {UUID(str(item["ColleagueID"])): AssignmentStatus(str(item["AssignmentStatus"]))
                       for item in self.repository.list_rows("EventAssignments")
                       if str(item.get("EventID")) == str(row.get("EventID")) and not item.get("DeletedAt")}
        leads = [person for item in self.repository.list_rows("EventAssignments")
                 if str(item.get("EventID")) == str(row.get("EventID")) and str(item.get("AssignedRole", "")).upper() == "LEAD"
                 and not item.get("DeletedAt") for person in [UUID(str(item["ColleagueID"]))]]
        return ScheduledEvent(event_id=UUID(str(row["EventID"])), title=str(row.get("Title") or ""),
            start_at=datetime.fromisoformat(str(row["StartDateTimeUTC"])), end_at=datetime.fromisoformat(str(row["EndDateTimeUTC"])),
            lead_colleague_id=leads[0] if leads else None, assignments=assignments,
            coverage_required=self._as_bool(row.get("CoverageRequired")))

    @staticmethod
    def _as_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            return value.strip().lower() in {"true", "1", "yes"}
        return bool(value)

    @staticmethod
    def _rule(row: dict[str, Any]) -> ConflictRule:
        config = row.get("ConfigJSON") or {}
        if isinstance(config, str):
            try:
                parsed = json.loads(config)
            except json.JSONDecodeError:
                parsed = {}
            config = parsed if isinstance(parsed, dict) else {}
        severity = config.get("severity") or config.get("Severity") or row.get("Severity") or "WARNING"
        return ConflictRule(rule_id=UUID(str(row["RuleID"])), conflict_type=OperationalConflictType(str(row["ConflictType"])),
            enabled=row.get("Enabled") is not False, threshold_minutes=int(row.get("ThresholdMinutes") or 0),
            severity=OperationalConflictSeverity(str(severity)), version=int(row.get("Version") or 1))

    @staticmethod
    def _detected(row: dict[str, Any]) -> DetectedConflict:
        return DetectedConflict(conflict_id=UUID(str(row["ConflictID"])), fingerprint=ConflictService._fingerprint(row),
            event_id=UUID(str(row["EventID"])), related_event_id=UUID(str(row["RelatedEventID"])) if row.get("RelatedEventID") else None,
            colleague_id=UUID(str(row["ColleagueID"])) if row.get("ColleagueID") else None,
            conflict_type=OperationalConflictType(str(row["ConflictType"])), severity=OperationalConflictSeverity(str(row["Severity"])),
            reason_code=str(row["ReasonCode"]), reason_text=str(row["ReasonText"]), suggested_action=str(row["SuggestedAction"]),
            conflict_status=OperationalConflictStatus(str(row["ConflictStatus"])), detected_at=datetime.fromisoformat(str(row["DetectedAt"])),
            last_calculated_at=datetime.fromisoformat(str(row["LastCalculatedAt"])), rule_id=UUID(str(row["RuleID"])),
            rule_version=int(row["RuleVersion"]), resolved_at=datetime.fromisoformat(str(row["ResolvedAt"])) if row.get("ResolvedAt") else None,
            version=int(row.get("Version") or 1))

    @staticmethod
    def _fingerprint(item: DetectedConflict | dict[str, Any]) -> str:
        if isinstance(item, DetectedConflict): return item.fingerprint
        from app.conflicts.engine import OperationalRiskEngine
        return OperationalRiskEngine._fingerprint(OperationalConflictType(str(item["ConflictType"])), UUID(str(item["EventID"])),
            UUID(str(item["RelatedEventID"])) if item.get("RelatedEventID") else None, UUID(str(item["ColleagueID"])) if item.get("ColleagueID") else None)

    @staticmethod
    def _record(item: DetectedConflict, user: ApplicationUser, *, now: datetime | None) -> dict[str, Any]:
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        return {"ConflictID": str(item.conflict_id), "EventID": str(item.event_id), "RelatedEventID": str(item.related_event_id) if item.related_event_id else None,
            "ColleagueID": str(item.colleague_id) if item.colleague_id else None, "ConflictType": item.conflict_type.value, "Severity": item.severity.value,
            "ReasonCode": item.reason_code, "ReasonText": item.reason_text, "SuggestedAction": item.suggested_action,
            "ConflictStatus": item.conflict_status.value, "DetectedAt": item.detected_at.isoformat(), "LastCalculatedAt": item.last_calculated_at.isoformat(),
            "RuleID": str(item.rule_id), "RuleVersion": item.rule_version, "ResolvedAt": item.resolved_at.isoformat() if item.resolved_at else None,
            "ResolvedBy": None, "Version": item.version, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp,
            "UpdatedBy": str(user.user_id), "DeletedAt": None}

    @staticmethod
    def _recalculation_intent_fingerprint(rules: list[ConflictRule], calculated: list[DetectedConflict]) -> str:
        stable_calculated = [{"fingerprint": item.fingerprint, "conflict_type": item.conflict_type.value,
                              "severity": item.severity.value, "reason_code": item.reason_code,
                              "reason_text": item.reason_text, "suggested_action": item.suggested_action,
                              "rule_id": str(item.rule_id), "rule_version": item.rule_version}
                             for item in calculated]
        payload = {"operation": "CONFLICT_RECALCULATE",
                   "rules": [rule.model_dump(mode="json") for rule in rules],
                   "calculated": stable_calculated}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


class ConflictServiceUnavailable(RuntimeError):
    pass


class UnavailableConflictService:
    def list(self, *args, **kwargs): raise ConflictServiceUnavailable("authoritative conflict repository is not configured")
    def recalculate(self, *args, **kwargs): raise ConflictServiceUnavailable("authoritative conflict repository is not configured")
    def update_status(self, *args, **kwargs): raise ConflictServiceUnavailable("authoritative conflict repository is not configured")
