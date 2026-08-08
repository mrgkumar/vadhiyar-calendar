from pathlib import Path

import yaml

from scripts.bootstrap_sheets import ROOT, build_bootstrap_plan, credential_free_workbook, existing_header


def test_bootstrap_plan_creates_missing_sheets_and_blank_headers_only() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    first = next(iter(schema))
    plan = build_bootstrap_plan(schema, {first}, {first: schema[first]})
    assert len(plan["addSheets"]) == len(schema) - 1
    assert all(item["addSheet"]["properties"]["title"] != first for item in plan["addSheets"])
    assert all(item["sheet"] != first for item in plan["headerUpdates"])


def test_bootstrap_plan_rejects_existing_header_drift() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    first = next(iter(schema))
    try:
        build_bootstrap_plan(schema, {first}, {first: ["wrong"]})
    except ValueError as error:
        assert str(error) == f"existing worksheet has header drift: {first}"
    else:
        raise AssertionError("header drift must fail before any apply request")


def test_bootstrap_rejects_data_below_a_blank_header() -> None:
    try:
        existing_header("Clients", [[], ["unexpected-data"]])
    except ValueError as error:
        assert str(error) == "existing worksheet has data but no header: Clients"
    else:
        raise AssertionError("headerless data must not be overwritten")


def test_credential_free_plan_contains_the_same_defaults_as_apply() -> None:
    schema = yaml.safe_load((ROOT / "contracts/sheet_schema.yaml").read_text())["worksheets"]
    workbook = credential_free_workbook(schema)
    assert len(workbook["worksheets"]["SystemState"]["rows"]) == 4
    assert len(workbook["worksheets"]["EventTypes"]["rows"]) == 5
    assert len(workbook["worksheets"]["ConflictRules"]["rows"]) == 4
