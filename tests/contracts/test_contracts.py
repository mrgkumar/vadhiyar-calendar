import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_contract_validator() -> None:
    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_contracts.py")], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "contracts: OK" in result.stdout


def test_contract_validator_is_credential_free_with_ambient_production_environment() -> None:
    import os

    environment = os.environ.copy()
    environment.update({"ENVIRONMENT": "production", "AUTH_MODE": "google", "VADHIYAR_RUNTIME_MODE": "google"})
    result = subprocess.run([sys.executable, str(ROOT / "scripts/validate_contracts.py")], cwd=ROOT, env=environment, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_every_canonical_enum_is_unique() -> None:
    import json

    enums = json.loads((ROOT / "contracts/enums.json").read_text())
    assert enums
    assert all(isinstance(values, list) and len(values) == len(set(values)) for values in enums.values())


def test_inline_openapi_enum_values_match_canonical_bundle() -> None:
    import json
    import yaml

    enums = json.loads((ROOT / "contracts/enums.json").read_text())
    schemas = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())["components"]["schemas"]
    expected = {tuple(enums[name]) for name in {
        "roles", "contactTypes", "taskRelatedEntityTypes", "outreachChannels",
    }}

    def collect(value: object) -> set[tuple[object, ...]]:
        found: set[tuple[object, ...]] = set()
        if isinstance(value, dict):
            if isinstance(value.get("enum"), list):
                found.add(tuple(value["enum"]))
            for child in value.values():
                found |= collect(child)
        elif isinstance(value, list):
            for child in value:
                found |= collect(child)
        return found

    assert expected <= collect(schemas)


def test_bootstrap_and_schema_verifier(tmp_path: Path) -> None:
    plan = tmp_path / "workbook.json"
    subprocess.run([sys.executable, str(ROOT / "scripts/bootstrap_sheets.py"), "--output", str(plan)], cwd=ROOT, check=True)
    result = subprocess.run([sys.executable, str(ROOT / "scripts/verify_sheets.py"), "--input", str(plan)], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "schema verification: OK" in result.stdout


def test_events_and_series_carry_explicit_coverage_requirement() -> None:
    import yaml

    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    assert "CoverageRequired" in schema["Events"]
    assert "DefaultCoverageRequired" in schema["EventSeries"]


def test_colleague_contact_lifecycle_is_contractually_scoped() -> None:
    import yaml

    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    path = contract["paths"]["/colleagues/{colleagueId}/contacts/{contactId}"]
    assert path["patch"]["operationId"] == "updateColleagueContact"
    assert path["delete"]["operationId"] == "archiveColleagueContact"
    assert "required" not in contract["components"]["schemas"]["ContactPatch"]


def test_important_date_lifecycle_is_contractually_scoped() -> None:
    import yaml

    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    path = contract["paths"]["/clients/{clientId}/important-dates/{importantDateId}"]
    assert path["patch"]["operationId"] == "updateClientImportantDate"
    assert path["delete"]["operationId"] == "archiveClientImportantDate"
    assert "required" not in contract["components"]["schemas"]["ImportantDatePatch"]


def test_event_series_contract_includes_authoritative_defaults() -> None:
    import yaml

    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    properties = contract["components"]["schemas"]["EventSeriesInput"]["properties"]
    assert {"defaultDurationMinutes", "defaultLocation", "defaultMapsUrl", "defaultRequirements", "defaultCoverageRequired"} <= set(properties)


def test_nullable_patch_fields_match_backend_clear_semantics() -> None:
    import yaml

    schemas = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())["components"]["schemas"]
    expected = {
        "ClientFields": {"familyName", "preferredLanguage", "preferredContactMethod", "addressLine", "locality", "city", "postalCode", "mapsUrl", "generalNotes"},
        "ColleaguePatch": {"roleDescription", "seniority", "area", "notes"},
        "EventTypePatch": {"defaultPreparationNote", "defaultRequirements"},
        "EventPatch": {"endDateTimeUtc", "location", "mapsUrl", "requirements", "assistantVisibleNotes", "internalNotes"},
        "TaskPatch": {"waitingOn", "note"},
        "ImportantDatePatch": {"linkedEventSeriesId", "notes"},
    }
    for schema_name, fields in expected.items():
        properties = schemas[schema_name].get("properties", {})
        for field in fields:
            assert "null" in properties[field]["type"], f"{schema_name}.{field} must accept null clears"

    assignment_patch = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())["paths"]["/assignments/{assignmentId}"]["patch"]["requestBody"]["content"]["application/json"]["schema"]["properties"]
    assert "null" in assignment_patch["assistantNote"]["type"]
