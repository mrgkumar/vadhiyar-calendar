from __future__ import annotations

import re
from pathlib import Path

import yaml

from app.main import app


ROOT = Path(__file__).resolve().parents[2]


def _canonical_path(path: str) -> str:
    path = path.removeprefix("/api/v1")
    return re.sub(r"\{[^}]+\}", "{}", path)


def _operations(paths: dict[str, dict[str, object]]) -> dict[str, set[str]]:
    return {
        _canonical_path(path): {method for method in operations if method in {"get", "post", "patch", "put", "delete"}}
        for path, operations in paths.items()
    }


def test_fastapi_route_surface_matches_normative_openapi() -> None:
    contract = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text())
    actual = _operations(app.openapi()["paths"])
    expected = _operations(contract["paths"])
    assert set(actual) == set(expected)
    for path in expected:
        assert actual[path] == expected[path], path
