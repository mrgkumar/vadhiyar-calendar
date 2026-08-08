from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from app.models.enums import OperationalConflictSeverity, OperationalConflictType, RecordState


def _stable_id(kind: str, key: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"vadhiyar-calendar/default/{kind}/{key}"))


def default_seed_rows(
    existing: dict[str, list[dict[str, Any]]],
    *,
    now: datetime | None = None,
    actor: str = "SYSTEM_BOOTSTRAP",
    dataset_generation: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Return only missing, deterministic system/catalog/rule rows.

    These are product configuration, not client, family, or colleague data.
    Existing rows are never overwritten; repeated calls are idempotent by
    stable IDs and SystemState keys.
    """
    timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
    result: dict[str, list[dict[str, Any]]] = {"SystemState": [], "EventTypes": [], "ConflictRules": []}

    existing_state = {str(row.get("Key")): row for row in existing.get("SystemState", []) if not row.get("DeletedAt")}
    state_values = {
        "SCHEMA_VERSION": "3",
        "DATASET_GENERATION": dataset_generation or str(uuid4()),
        "MINIMUM_VALID_CURSOR": "0",
        "CONFLICT_RULES_VERSION": "1",
    }
    for key, value in state_values.items():
        if key not in existing_state:
            result["SystemState"].append({"Key": key, "Value": value, "UpdatedAt": timestamp})

    existing_event_types = {str(row.get("EventTypeID")) for row in existing.get("EventTypes", []) if not row.get("DeletedAt")}
    event_types = [
        ("griha-pravesh", "Griha Pravesh", 120, "Confirm venue access and required puja materials."),
        ("upanayanam", "Upanayanam", 180, "Confirm family schedule and ritual materials."),
        ("shraddham", "Shraddham", 120, "Confirm tithi details and venue preparation."),
        ("satyanarayana-puja", "Satyanarayana Puja", 120, "Confirm altar space and puja materials."),
        ("ganapati-homam", "Ganapati Homam", 120, "Confirm homam space, fire safety, and materials."),
    ]
    for key, name, duration, preparation in event_types:
        event_type_id = _stable_id("event-type", key)
        if event_type_id in existing_event_types:
            continue
        result["EventTypes"].append({
            "EventTypeID": event_type_id, "Name": name, "DefaultDurationMinutes": duration,
            "DefaultPreparationNote": preparation, "DefaultRequirements": None,
            "RecordState": RecordState.ACTIVE.value, "SortOrder": len(result["EventTypes"]) + 1,
            "Version": 1, "CreatedAt": timestamp, "CreatedBy": actor,
            "UpdatedAt": timestamp, "UpdatedBy": actor, "DeletedAt": None,
        })

    existing_rules = {str(row.get("RuleID")) for row in existing.get("ConflictRules", []) if not row.get("DeletedAt")}
    rules = [
        ("assignment-overlap", "Assignment overlap", OperationalConflictType.ASSIGNMENT_OVERLAP, 0, OperationalConflictSeverity.WARNING),
        ("lead-overlap", "Lead overlap", OperationalConflictType.LEAD_OVERLAP, 0, OperationalConflictSeverity.WARNING),
        ("time-buffer", "Travel and preparation buffer", OperationalConflictType.TIME_BUFFER, 30, OperationalConflictSeverity.WARNING),
        ("coverage-gap", "Assistant coverage gap", OperationalConflictType.COVERAGE_GAP, 0, OperationalConflictSeverity.CRITICAL),
    ]
    for sort_order, (key, name, conflict_type, threshold, severity) in enumerate(rules, start=1):
        rule_id = _stable_id("conflict-rule", key)
        if rule_id in existing_rules:
            continue
        result["ConflictRules"].append({
            "RuleID": rule_id, "Name": name, "ConflictType": conflict_type.value,
            "Enabled": True, "ThresholdMinutes": threshold, "ConfigJSON": "{}",
            "SortOrder": sort_order, "Version": 1, "CreatedAt": timestamp,
            "CreatedBy": actor, "UpdatedAt": timestamp, "UpdatedBy": actor, "DeletedAt": None,
        })
    return result
