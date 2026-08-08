#!/usr/bin/env python3
"""Phase 0B GIS-to-session smoke test.

Default execution is a safe status report. ``--live`` requires a real GIS ID
token and deployed API; it never fabricates a credential or prints the token.
"""
from __future__ import annotations

import argparse
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="exchange a real GIS ID token against a deployed API")
    args = parser.parse_args()
    if not args.live:
        print("NOT YET VERIFIED: set SMOKE_TEST_API_ORIGIN, SMOKE_TEST_APP_ORIGIN, and SMOKE_TEST_GOOGLE_ID_TOKEN, then rerun with --live.")
        return 0
    origin = os.environ.get("SMOKE_TEST_API_ORIGIN", "").rstrip("/")
    app_origin = os.environ.get("SMOKE_TEST_APP_ORIGIN", "").rstrip("/")
    credential = os.environ.get("SMOKE_TEST_GOOGLE_ID_TOKEN", "")
    if not origin or not app_origin or not credential:
        raise SystemExit("SMOKE_TEST_API_ORIGIN, SMOKE_TEST_APP_ORIGIN, and SMOKE_TEST_GOOGLE_ID_TOKEN are required for --live")
    request = Request(f"{origin}/api/v1/auth/exchange", data=json.dumps({"credential": credential}).encode(), headers={"Accept": "application/json", "Content-Type": "application/json", "Origin": app_origin}, method="POST")
    try:
        with urlopen(request, timeout=20) as response:
            body = json.loads(response.read())
            cookies = "\n".join(value for key, value in response.headers.items() if key.lower() == "set-cookie")
            if not all(isinstance(body.get(field), str) and body[field] for field in ("user_id", "email", "role")):
                raise SystemExit("GIS smoke verification failed: exchange response is missing user fields")
            if "vadhiyar_session=" not in cookies or "vadhiyar_csrf=" not in cookies:
                raise SystemExit("GIS smoke verification failed: expected session and CSRF cookies were not set")
            session_cookie = next(value for value in cookies.splitlines() if value.startswith("vadhiyar_session="))
            csrf_cookie = next(value for value in cookies.splitlines() if value.startswith("vadhiyar_csrf="))
            if "HttpOnly" not in session_cookie or "HttpOnly" in csrf_cookie:
                raise SystemExit("GIS smoke verification failed: session/CSRF HttpOnly attributes are incorrect")
            if "SameSite=Lax" not in session_cookie or "SameSite=Lax" not in csrf_cookie:
                raise SystemExit("GIS smoke verification failed: expected SameSite=Lax cookies")
            if origin.startswith("https://") and ("Secure" not in session_cookie or "Secure" not in csrf_cookie):
                raise SystemExit("GIS smoke verification failed: HTTPS exchange did not set Secure cookies")
            if response.headers.get("Access-Control-Allow-Origin") != app_origin or response.headers.get("Access-Control-Allow-Credentials") != "true":
                raise SystemExit("GIS smoke verification failed: credentialed CORS response did not match the frontend origin")
    except HTTPError as error:
        raise SystemExit(f"GIS smoke verification failed: API returned HTTP {error.code}") from error
    except URLError as error:
        raise SystemExit(f"GIS smoke verification failed: API was unreachable ({error.reason})") from error
    print(f"PROVEN: GIS ID token exchange created an application session for {body['email']} with role {body['role']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
