from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_cloud_run_image_builds_from_root_and_contains_canonical_contracts() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert "COPY backend/pyproject.toml ./" in dockerfile
    assert "COPY backend/app ./app" in dockerfile
    assert "COPY contracts ./contracts" in dockerfile
    assert "pip install --no-cache-dir '.[google]'" in dockerfile
    assert "USER app" in dockerfile


def test_container_context_excludes_local_and_frontend_artifacts() -> None:
    dockerignore = (ROOT / ".dockerignore").read_text()
    assert ".git" in dockerignore
    assert ".venv" in dockerignore
    assert "frontend/node_modules" in dockerignore
