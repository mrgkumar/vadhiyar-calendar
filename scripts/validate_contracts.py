#!/usr/bin/env python3
"""Validate the machine-readable v1.2 contract bundle without Google credentials."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    raise ValueError(message)


def main() -> int:
    enums = json.loads((ROOT / "contracts/enums.json").read_text())
    requirements = yaml.safe_load((ROOT / "contracts/requirements.yaml").read_text())
    sheet = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())
    openapi = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())

    requirement_ids = [item["id"] for item in requirements["functionalRequirements"]]
    catalog_ids = sorted(set(re.findall(r"\bFR-\d{3}\b", (ROOT / "docs/18_REQUIREMENTS_CATALOG.md").read_text())))
    if requirement_ids != [f"FR-{i:03}" for i in range(1, 47)] or catalog_ids != requirement_ids:
        fail("requirements.yaml and docs/18_REQUIREMENTS_CATALOG.md must contain FR-001..FR-046 in order")

    worksheets = sheet["worksheets"]
    if len(worksheets) != 21 or len(set(worksheets)) != 21:
        fail("sheet schema must contain 21 unique worksheets")
    for name, columns in worksheets.items():
        if not columns or len(columns) != len(set(columns)):
            fail(f"worksheet {name} has missing or duplicate columns")

    schemas = openapi["components"]["schemas"]
    for enum_name, values in enums.items():
        if not isinstance(values, list) or len(values) != len(set(values)):
            fail(f"duplicate or malformed enum values: {enum_name}")

    def collect_enums(value: object) -> list[list[object]]:
        found: list[list[object]] = []
        if isinstance(value, dict):
            candidate = value.get("enum")
            if isinstance(candidate, list):
                found.append(candidate)
            for child in value.values():
                found.extend(collect_enums(child))
        elif isinstance(value, list):
            for child in value:
                found.extend(collect_enums(child))
        return found

    openapi_enum_lists = {tuple(values) for values in collect_enums(schemas)}
    inline_openapi_enums = {
        "roles", "contactTypes", "taskRelatedEntityTypes", "outreachChannels",
    }
    for enum_name in inline_openapi_enums:
        if tuple(enums[enum_name]) not in openapi_enum_lists:
            fail(f"inline OpenAPI enum drift: {enum_name}")
    enum_pairs = {
        "recordStates": "RecordState", "eventLifecycleStatuses": "EventLifecycleStatus",
        "clientConfirmationStatuses": "ClientConfirmationStatus", "assignmentStatuses": "AssignmentStatus",
        "assistantCoverageStatuses": "AssistantCoverageStatus", "eventReadinessStatuses": "EventReadinessStatus",
        "taskStatuses": "TaskStatus", "operationalConflictStatuses": "OperationalConflictStatus",
        "recurrenceModes": "RecurrenceMode", "importantDateModes": "ImportantDateMode",
    }
    for enum_name, schema_name in enum_pairs.items():
        if enums[enum_name] != schemas[schema_name]["enum"]:
            fail(f"enum drift: {enum_name} vs {schema_name}")

    required_paths = {
        "/auth/logout", "/clients/{clientId}/contacts", "/clients/{clientId}/important-dates",
        "/colleagues", "/colleagues/{colleagueId}/contacts/{contactId}", "/clients/{clientId}/important-dates/{importantDateId}", "/event-types", "/users", "/assignments", "/intake-requests",
        "/intake-requests/import", "/intake-requests/{intakeRequestId}/review", "/tasks/{taskId}",
        "/event-series/{seriesId}/reconciliation-preview", "/event-series/{seriesId}/reconcile",
    }
    missing_paths = required_paths - set(openapi["paths"])
    if missing_paths:
        fail(f"missing required OpenAPI paths: {sorted(missing_paths)}")

    client_input = schemas["ClientInput"]
    if client_input.get("required") != ["client", "contacts"]:
        fail("ClientInput must require nested client and contacts")
    if "AssistantCoverageStatus" in schemas["EventInput"].get("properties", {}) or "ReadinessStatus" in schemas["EventInput"].get("properties", {}):
        fail("derived event state must not be client-writable")

    print(f"contracts: OK ({len(requirement_ids)} requirements, {len(worksheets)} worksheets, {len(openapi['paths'])} paths)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        print(f"contracts: FAILED: {error}", file=sys.stderr)
        raise SystemExit(1)
