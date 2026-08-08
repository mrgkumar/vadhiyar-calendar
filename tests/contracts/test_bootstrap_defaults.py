from datetime import UTC, datetime

from app.bootstrap.defaults import default_seed_rows


def test_default_seed_rows_are_deterministic_and_idempotent() -> None:
    now = datetime(2026, 8, 8, tzinfo=UTC)
    first = default_seed_rows({}, now=now, dataset_generation="fictional-generation")
    assert len(first["SystemState"]) == 4
    assert len(first["EventTypes"]) == 5
    assert len(first["ConflictRules"]) == 4
    second = default_seed_rows(first, now=now, dataset_generation="different-generation")
    assert second == {"SystemState": [], "EventTypes": [], "ConflictRules": []}
    assert all(row["CreatedBy"] == "SYSTEM_BOOTSTRAP" for row in first["EventTypes"] + first["ConflictRules"])


def test_existing_default_rows_are_never_overwritten() -> None:
    seed = default_seed_rows({}, dataset_generation="fictional-generation")
    changed = {**seed["EventTypes"][0], "Name": "Locally configured name"}
    next_rows = default_seed_rows({"EventTypes": [changed], "SystemState": seed["SystemState"], "ConflictRules": seed["ConflictRules"]}, dataset_generation="new-generation")
    assert all(row["EventTypeID"] != changed["EventTypeID"] for row in next_rows["EventTypes"])
