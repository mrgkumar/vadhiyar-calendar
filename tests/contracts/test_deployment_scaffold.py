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


def test_cloud_run_workflow_is_manual_and_secret_safe() -> None:
    workflow = (ROOT / "infra/cloudrun/deploy.yml").read_text()
    assert "workflow_dispatch" in workflow
    assert "google-github-actions/auth@v2" in workflow
    assert "id-token: write" in workflow
    assert "--source ." in workflow
    assert "--max 1" in workflow
    assert "--concurrency 1" in workflow
    assert "--set-secrets \"SESSION_SECRET=" in workflow
    assert "SESSION_SECRET:" not in workflow
