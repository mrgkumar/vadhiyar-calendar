#!/usr/bin/env python3
"""Exercise the mounted local FastAPI surface without credentials."""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _status_and_body(request: Request) -> tuple[int, bytes]:
    try:
        with urlopen(request, timeout=2) as response:
            return response.status, response.read()
    except HTTPError as error:
        return error.code, error.read()


def _run() -> None:
    port = _free_port()
    origin = f"http://127.0.0.1:{port}"
    environment = os.environ.copy()
    environment.update({"ENVIRONMENT": "local", "VADHIYAR_RUNTIME_MODE": "unavailable",
                        "APP_ORIGIN": "http://localhost:5173", "API_ORIGIN": origin,
                        "PYTHONPATH": str(ROOT / "backend")})
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        live = ready = None
        for _ in range(40):
            try:
                live = urlopen(Request(f"{origin}/api/v1/health/live"), timeout=0.5)
                ready = urlopen(Request(f"{origin}/api/v1/health/ready"), timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        if live is None or ready is None:
            raise SystemExit("local API smoke failed: Uvicorn did not become ready")
        if live.status != 200 or live.read() != b'{"status":"alive"}':
            raise SystemExit(f"local API smoke failed: live returned HTTP {live.status}")
        if ready.status != 200 or '"status":"ready"' not in ready.read().decode():
            raise SystemExit(f"local API smoke failed: ready returned HTTP {ready.status}")
        protected_status, protected_body = _status_and_body(Request(f"{origin}/api/v1/events"))
        if protected_status != 401 or b"AUTH_REQUIRED" not in protected_body:
            raise SystemExit(
                "local API smoke failed: protected event route did not fail closed "
                f"without a session (HTTP {protected_status})"
            )
        required_headers = {"x-content-type-options", "x-frame-options", "content-security-policy", "cache-control", "x-request-id"}
        missing = required_headers - {key.lower() for key in live.headers}
        if missing:
            raise SystemExit(f"local API smoke failed: missing security headers {sorted(missing)}")
        if live.headers.get("Cache-Control") != "no-store":
            raise SystemExit("local API smoke failed: API responses must disable HTTP caching")
        preflight = urlopen(Request(
            f"{origin}/api/v1/events",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "PATCH",
                "Access-Control-Request-Headers": "content-type,if-match-version,x-csrf-token,idempotency-key",
            },
            method="OPTIONS",
        ), timeout=2)
        if preflight.status != 200:
            raise SystemExit(f"local API smoke failed: CORS preflight returned HTTP {preflight.status}")
        if preflight.headers.get("Access-Control-Allow-Origin") != "http://localhost:5173":
            raise SystemExit("local API smoke failed: CORS preflight did not echo the configured origin")
        if preflight.headers.get("Access-Control-Allow-Credentials") != "true":
            raise SystemExit("local API smoke failed: CORS preflight did not allow credentials")
        allowed_headers = {item.strip().lower() for item in preflight.headers.get("Access-Control-Allow-Headers", "").split(",")}
        required_headers = {"content-type", "if-match-version", "x-csrf-token", "idempotency-key"}
        if not required_headers.issubset(allowed_headers):
            raise SystemExit(f"local API smoke failed: CORS preflight omitted headers {sorted(required_headers - allowed_headers)}")
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    print("PROVEN: mounted local FastAPI health routes and security middleware passed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    _run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
