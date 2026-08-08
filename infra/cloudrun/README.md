# Cloud Run deployment scaffold

Phase 0B deployment is not yet verified. The eventual deployment must use Python 3.12, one Cloud Run instance, concurrency 1, one worker, Secret Manager-backed configuration, and a dedicated least-privilege service account.

Required smoke command after external setup:

```bash
gcloud run deploy vadhiyar-calendar-api --source backend --region REGION --max 1 --concurrency 1
curl -fsS https://api.example.in/api/v1/health/live
```

The image installs the optional `backend[google]` dependencies. Production
configuration must be supplied through Secret Manager/environment wiring, at
minimum `ENVIRONMENT=production`, `AUTH_MODE=google`, `VADHIYAR_RUNTIME_MODE=google`, `GOOGLE_OAUTH_CLIENT_ID`,
`OPERATIONAL_SPREADSHEET_ID`, `CALENDAR_ID`,
`PANCHANGAM_SOURCE_SPREADSHEET_ID`, `SESSION_SECRET`, HTTPS `APP_ORIGIN` and
`API_ORIGIN`, and `SESSION_COOKIE_SECURE=true`. The runtime must not set
`VADHIYAR_RUNTIME_MODE=local`. In `google` mode the backend composes the
Sheets adapter with ADC; missing configuration or ADC causes readiness/API
dependencies to fail closed rather than selecting an in-memory repository.
