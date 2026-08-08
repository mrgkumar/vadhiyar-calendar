import re
from pathlib import Path

import yaml

from app.main import app


def _normalized_path(path: str) -> str:
    path = path.removeprefix("/api/v1")
    return re.sub(r"\{[^}]+\}", "{}", path)


def test_fastapi_routes_match_normative_openapi_paths_and_methods() -> None:
    contract = yaml.safe_load((Path(__file__).parents[2] / "contracts/openapi.yaml").read_text())
    contract_routes = {
        _normalized_path(path): set(methods)
        for path, methods in contract["paths"].items()
    }
    runtime_routes = {
        _normalized_path(path): set(methods)
        for path, methods in app.openapi()["paths"].items()
    }

    assert runtime_routes == contract_routes
