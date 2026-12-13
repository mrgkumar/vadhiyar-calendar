#!/usr/bin/env python3
"""Validate the machine-readable v1.2 contract bundle without Google credentials."""
from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def normalized_route(path: str) -> str:
    """Make FastAPI snake-case path parameters comparable to contract names."""
    return re.sub(r"\{[^}]+\}", "{}", path)


def backend_route_surface() -> set[tuple[str, str]]:
    """Read the mounted FastAPI route surface without requiring Google setup."""
    sys.path.insert(0, str(ROOT / "backend"))
    keys = ("ENVIRONMENT", "AUTH_MODE", "VADHIYAR_RUNTIME_MODE")
    original = {key: os.environ.get(key) for key in keys}
    os.environ.update({"ENVIRONMENT": "local", "AUTH_MODE": "unavailable", "VADHIYAR_RUNTIME_MODE": "unavailable"})
    try:
        from app.main import app
    finally:
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    prefix = "/api/v1"
    return {
        (method.upper(), normalized_route(path.removeprefix(prefix)))
        for path, item in app.openapi()["paths"].items()
        for method in item
        if method.lower() in {"get", "post", "patch", "delete", "put"}
    }


def fail(message: str) -> None:
    raise ValueError(message)


def backend_enum_bindings() -> dict[str, str]:
    """Read the backend's generated enum bindings without importing the app."""
    source = (ROOT / "backend/app/models/enums.py").read_text()
    tree = ast.parse(source)
    bindings: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        value = node.value
        if not isinstance(target, ast.Name) or not isinstance(value, ast.Call):
            continue
        if not isinstance(value.func, ast.Name) or value.func.id != "contract_enum":
            continue
        if len(value.args) != 2 or not all(isinstance(arg, ast.Constant) for arg in value.args):
            continue
        bindings[target.id] = str(value.args[1].value)
    return bindings


def frontend_enum_bindings() -> dict[str, str]:
    """Read the frontend's direct imports from the canonical JSON contract."""
    source = (ROOT / "frontend/src/domain/enums.ts").read_text()
    return dict(re.findall(r"export const (\w+) = contractEnums\.(\w+);", source))


def main() -> int:
    enums = json.loads((ROOT / "contracts/enums.json").read_text())
    requirements = yaml.safe_load((ROOT / "contracts/requirements.yaml").read_text())
    sheet = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())
    openapi = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    serverless = yaml.safe_load((ROOT / "contracts/serverless_pilot.yaml").read_text())

    if serverless["filePurposes"] != ["master", "assistant-projection", "assistant-requests"]:
        fail("serverless pilot file purposes drift")
    if serverless["requestStates"] != ["QUEUED", "SUBMITTED", "APPROVED", "REJECTED", "STALE", "REVOKED"]:
        fail("serverless pilot request states drift")
    if serverless["encryption"]["algorithm"] != "AES-256-GCM" or serverless["encryption"]["requestKeyWrapping"] != "RSA-OAEP-SHA-256":
        fail("serverless pilot encryption contract drift")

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
    security_schemes = openapi["components"].get("securitySchemes", {})
    if security_schemes.get("SessionCookie", {}).get("in") != "cookie" or security_schemes.get("SessionCookie", {}).get("name") != "vadhiyar_session":
        fail("OpenAPI must declare the HttpOnly application session cookie")
    if security_schemes.get("CsrfHeader", {}).get("in") != "header" or security_schemes.get("CsrfHeader", {}).get("name") != "X-CSRF-Token":
        fail("OpenAPI must declare the CSRF header scheme")
    if openapi.get("security") != [{"SessionCookie": []}]:
        fail("OpenAPI must require the session cookie by default")
    for public_path, method in (("/health/live", "get"), ("/health/ready", "get"), ("/auth/exchange", "post")):
        if openapi["paths"].get(public_path, {}).get(method, {}).get("security") != []:
            fail(f"OpenAPI public operation must override session security: {method.upper()} {public_path}")
    for enum_name, values in enums.items():
        if not isinstance(values, list) or len(values) != len(set(values)):
            fail(f"duplicate or malformed enum values: {enum_name}")

    expected_backend = {
        "Role": "roles", "RecordState": "recordStates",
        "EventLifecycleStatus": "eventLifecycleStatuses", "ClientConfirmationStatus": "clientConfirmationStatuses",
        "AssignmentStatus": "assignmentStatuses", "AssistantCoverageStatus": "assistantCoverageStatuses",
        "EventReadinessStatus": "eventReadinessStatuses", "TaskStatus": "taskStatuses",
        "TaskRelatedEntityType": "taskRelatedEntityTypes", "OperationalConflictType": "operationalConflictTypes",
        "OperationalConflictSeverity": "operationalConflictSeverities", "OperationalConflictStatus": "operationalConflictStatuses",
        "SeriesHealthStatus": "seriesHealthStatuses", "RecurrenceMode": "recurrenceModes",
        "OccurrenceSource": "occurrenceSources", "OutreachChannel": "outreachChannels",
        "SyncOperation": "syncOperations", "CalendarSyncStatus": "calendarSyncStatuses",
        "CalendarQueueOperation": "calendarQueueOperations", "ContactType": "contactTypes",
        "ImportantDateMode": "importantDateModes", "IntakeStatus": "intakeStatuses",
        "IntakeRequestType": "intakeRequestTypes", "Paksha": "pakshaValues",
    }
    if backend_enum_bindings() != expected_backend:
        fail("backend enum bindings must map every enum directly to enums.json")

    expected_frontend_keys = {
        "ROLES": "roles", "RECORD_STATES": "recordStates", "LIFECYCLE_STATUSES": "eventLifecycleStatuses",
        "CLIENT_CONFIRMATION_STATUSES": "clientConfirmationStatuses", "ASSIGNMENT_STATUSES": "assignmentStatuses",
        "COVERAGE_STATUSES": "assistantCoverageStatuses", "READINESS_STATUSES": "eventReadinessStatuses",
        "TASK_STATUSES": "taskStatuses", "TASK_RELATED_ENTITY_TYPES": "taskRelatedEntityTypes",
        "OPERATIONAL_CONFLICT_TYPES": "operationalConflictTypes", "OPERATIONAL_CONFLICT_SEVERITIES": "operationalConflictSeverities",
        "RECURRENCE_MODES": "recurrenceModes", "OCCURRENCE_SOURCES": "occurrenceSources",
        "SYNC_OPERATIONS": "syncOperations", "CALENDAR_SYNC_STATUSES": "calendarSyncStatuses",
        "CALENDAR_QUEUE_OPERATIONS": "calendarQueueOperations", "SERIES_HEALTH_STATUSES": "seriesHealthStatuses",
        "OUTREACH_CHANNELS": "outreachChannels", "OPERATIONAL_CONFLICT_STATUSES": "operationalConflictStatuses",
        "CONTACT_TYPES": "contactTypes", "IMPORTANT_DATE_MODES": "importantDateModes",
        "INTAKE_STATUSES": "intakeStatuses", "INTAKE_REQUEST_TYPES": "intakeRequestTypes", "PAKSHA_VALUES": "pakshaValues",
    }
    if frontend_enum_bindings() != expected_frontend_keys:
        fail("frontend enum bindings must map every enum directly to enums.json")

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

    contract_route_surface = {
        (method.upper(), normalized_route(path))
        for path, item in openapi["paths"].items()
        for method in item
        if method.lower() in {"get", "post", "patch", "delete", "put"}
    }
    actual_route_surface = backend_route_surface()
    missing_backend_routes = contract_route_surface - actual_route_surface
    undocumented_backend_routes = actual_route_surface - contract_route_surface
    if missing_backend_routes or undocumented_backend_routes:
        fail(
            "backend/OpenAPI route drift: "
            f"missing_backend={sorted(missing_backend_routes)}, "
            f"undocumented_backend={sorted(undocumented_backend_routes)}"
        )

    client_input = schemas["ClientInput"]
    if client_input.get("required") != ["client", "contacts"]:
        fail("ClientInput must require nested client and contacts")
    if "AssistantCoverageStatus" in schemas["EventInput"].get("properties", {}) or "ReadinessStatus" in schemas["EventInput"].get("properties", {}):
        fail("derived event state must not be client-writable")

    print(f"contracts: OK ({len(requirement_ids)} requirements, {len(worksheets)} worksheets, {len(openapi['paths'])} paths; backend route parity)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        print(f"contracts: FAILED: {error}", file=sys.stderr)
        raise SystemExit(1)
