from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_cloud_run_source_context_has_root_image_definition() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert "COPY backend/app ./app" in dockerfile
    assert "COPY contracts ./contracts" in dockerfile
    assert "uvicorn app.main:app" in dockerfile
    assert "USER app" in dockerfile
