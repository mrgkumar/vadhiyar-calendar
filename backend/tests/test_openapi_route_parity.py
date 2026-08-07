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

    actual_paths = {
        _canonical_path(path): operations
        for path, operations in app.openapi()["paths"].items()
    }
    for path, operations in contract["paths"].items():
        actual_operations = actual_paths[_canonical_path(path)]
        for method, specification in operations.items():
            assert actual_operations[method]["operationId"] == specification["operationId"], f"{method} {path}"
            expected_path_parameters = {
                _resolve_parameter(parameter, contract["components"]["parameters"])["name"]
                for parameter in specification.get("parameters", [])
                if _resolve_parameter(parameter, contract["components"]["parameters"]).get("in") == "path"
            }
            actual_path_parameters = {
                parameter["name"]
                for parameter in actual_operations[method].get("parameters", [])
                if parameter.get("in") == "path"
            }
            assert actual_path_parameters == expected_path_parameters, f"{method} {path} path parameters"


def _resolve_parameter(parameter: dict[str, object], definitions: dict[str, dict[str, object]]) -> dict[str, object]:
    reference = parameter.get("$ref")
    if isinstance(reference, str):
        return definitions[reference.rsplit("/", 1)[-1]]
    return parameter
