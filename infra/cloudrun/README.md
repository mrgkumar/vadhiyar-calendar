# Cloud Run deployment scaffold

Phase 0B deployment is not yet verified. The eventual deployment must use Python 3.12, one Cloud Run instance, concurrency 1, one worker, Secret Manager-backed configuration, and a dedicated least-privilege service account.

Required smoke command after external setup:

```bash
gcloud run deploy vadhiyar-calendar-api --source . --region REGION --max 1 --concurrency 1
curl -fsS https://api.example.in/api/v1/health/live
```

The source must be the repository root. The root `Dockerfile` copies the
canonical `contracts/` directory alongside `backend/app` so backend enum and
schema validation cannot fail because the contract package was omitted.

CI also builds this image without credentials. A successful image build proves
packaging only; it does not prove ADC, Sheets, Calendar, or deployed-session
behavior.

The image runs the API as a non-root `app` user. The root `.dockerignore`
excludes repository metadata, local virtual environments, frontend dependencies,
and generated test artifacts from the Cloud Run build context.

When the operational workbook exists, the explicit bootstrap command is:

```bash
OPERATIONAL_SPREADSHEET_ID=... python scripts/bootstrap_sheets.py --apply
```

It uses ADC, creates only missing worksheets, refuses existing header drift,
initializes headers in the canonical contract order, and seeds missing system,
event-type, and conflict-rule defaults without overwriting existing rows. This live write path
remains `NOT YET VERIFIED` until a dedicated workbook and service identity are
configured.

The image installs the optional `backend[google]` dependencies. Production
configuration must be supplied through Secret Manager/environment wiring, at
minimum `ENVIRONMENT=production`, `AUTH_MODE=google`, `VADHIYAR_RUNTIME_MODE=google`, `GOOGLE_OAUTH_CLIENT_ID`,
`OPERATIONAL_SPREADSHEET_ID`, `CALENDAR_ID`,
`PANCHANGAM_SOURCE_SPREADSHEET_ID`, `SESSION_SECRET`, HTTPS `APP_ORIGIN` and
`API_ORIGIN`, `SESSION_COOKIE_SECURE=true`, and (only after the concurrency ADR
conditions are verified) `GOOGLE_MUTATIONS_ENABLED=true`. The runtime must not set
`VADHIYAR_RUNTIME_MODE=local`. In `google` mode the backend composes the
Sheets adapter with ADC only when the explicit mutation gate is enabled;
missing configuration, ADC, or approval causes readiness/API dependencies to
fail closed rather than selecting an in-memory repository.

The manual GitHub Actions workflow at `infra/cloudrun/deploy.yml` uses GitHub
OIDC/WIF for deployment authentication and injects only the Secret Manager
reference for `SESSION_SECRET`. Configure these `cloud-run` environment values:

```text
GCP_PROJECT_ID
GCP_REGION
CLOUD_RUN_SERVICE_NAME
CLOUD_RUN_RUNTIME_SERVICE_ACCOUNT
SESSION_SECRET_NAME
GOOGLE_MUTATIONS_ENABLED
GOOGLE_OAUTH_CLIENT_ID
OPERATIONAL_SPREADSHEET_ID
CALENDAR_ID
PANCHANGAM_SOURCE_SPREADSHEET_ID
APP_ORIGIN
API_ORIGIN
DEFAULT_TIMEZONE
```

Configure these as GitHub Actions secrets:

```text
GCP_WORKLOAD_IDENTITY_PROVIDER
GCP_DEPLOY_SERVICE_ACCOUNT
```

The workflow is manual and remains `NOT YET VERIFIED` until the project,
workload identity, runtime service account, and Secret Manager secret exist.
Before deployment it runs contract, backend, and frontend checks; after
deployment it probes the public Cloud Run liveness endpoint. These workflow
checks do not prove Sheets, Calendar, or GIS behavior.
