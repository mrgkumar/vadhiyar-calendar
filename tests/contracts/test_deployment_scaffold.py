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
    assert "python scripts/validate_contracts.py" in workflow
    assert "python -m pytest -q backend/tests tests/contracts" in workflow
    assert "npm run lint" in workflow
    assert "/api/v1/health/live" in workflow


def test_ci_validates_credential_free_external_harnesses_without_live_flags() -> None:
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "python -m py_compile scripts/smoke_google_identity.py scripts/smoke_google_sheets.py scripts/smoke_google_calendar.py scripts/process_calendar_queue.py" in workflow
    assert "python scripts/smoke_google_identity.py" in workflow
    assert "python scripts/smoke_google_sheets.py" in workflow
    assert "python scripts/smoke_google_calendar.py" in workflow
    assert "python scripts/process_calendar_queue.py" in workflow
    assert "--live" not in workflow.split("Validate credential-free smoke harnesses", 1)[1].split("- run: python scripts/smoke_local_api.py", 1)[0]


def test_pages_workflow_runs_frontend_quality_gates_before_upload() -> None:
    workflow = (ROOT / "infra/github/pages.yml").read_text()
    assert "npm run lint" in workflow
    assert "npm run typecheck" in workflow
    assert "npm run test" in workflow
    assert "npm run build" in workflow


def test_operations_runbook_uses_repository_root_for_cloud_run_source() -> None:
    runbook = (ROOT / "docs/24_OPERATIONS_RUNBOOK.md").read_text()
    assert "gcloud run deploy vadhiyar-calendar-api --source ." in runbook
    assert "--source backend" not in runbook


def test_frontend_has_no_direct_google_data_service_or_secret_boundary() -> None:
    source = "\n".join(path.read_text() for path in (ROOT / "frontend/src").rglob("*.ts*"))
    forbidden = ("googleapis.com", "service_account", "private_key", "client_secret", "spreadsheets", "drive.google")
    assert not any(marker in source.lower() for marker in forbidden)
    assert "https://accounts.google.com/gsi/client" in source
