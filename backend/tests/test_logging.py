import json
import logging

from app.logging_config import JsonFormatter


def test_json_formatter_emits_safe_request_fields_without_credentials() -> None:
    record = logging.LogRecord("vadhiyar.http", logging.INFO, __file__, 1, "http_request", (), None)
    record.request_id = "fictional-request"
    record.method = "GET"
    record.path = "/api/v1/health/live"
    record.status_code = 200
    record.duration_ms = 1.25
    rendered = json.loads(JsonFormatter().format(record))
    assert rendered == {
        "duration_ms": 1.25, "level": "INFO", "logger": "vadhiyar.http", "message": "http_request",
        "method": "GET", "path": "/api/v1/health/live", "request_id": "fictional-request", "status_code": 200,
        "timestamp": rendered["timestamp"],
    }
    assert "cookie" not in rendered and "authorization" not in rendered
