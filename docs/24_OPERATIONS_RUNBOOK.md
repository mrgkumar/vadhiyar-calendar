# Operations Runbook

This runbook covers the credential-free local foundation and the external
verification boundary. It does not authorize production use of local fixtures.

## Local development

From the repository root:

```bash
source .venv/bin/activate
uvicorn app.main:app --app-dir backend --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm run dev
```

The local fixture shell is selected when `VITE_API_ORIGIN` is unset. It uses
demo records only. Set `VADHIYAR_RUNTIME_MODE=local` only for local
backend repository/service tests.

## Required local validation

```bash
.venv/bin/python scripts/validate_contracts.py
.venv/bin/python scripts/smoke_local_api.py
.venv/bin/python -m pytest -q
cd frontend && npm run lint && npm run typecheck && npm run test -- --run && npm run build
cd frontend && npm run test:e2e
```

The frontend commands must be run from `frontend/`; there is intentionally no
root JavaScript package.

The browser shell suite uses port `4173` by default. If that port is occupied,
run it on an explicitly available local port, for example:

```bash
PLAYWRIGHT_PORT=4175 npm run test:e2e
```

### Credential-free workbook backup/restore rehearsal

The JSON export format can be backed up and restored locally before a future
credentialed workbook operation. Backup validates the exact 21-sheet schema;
restore is preview-only unless `--apply` is explicitly supplied:

```bash
.venv/bin/python scripts/backup_workbook.py --input workbook.json --output workbook.backup.json
.venv/bin/python scripts/restore_workbook.py --input workbook.backup.json --output restored.json
.venv/bin/python scripts/restore_workbook.py --input workbook.backup.json --output restored.json --apply
```

These commands never access Google Sheets. A production workbook backup and
rollback still require external service-identity setup and an explicit
operational change procedure.

### Derived-state consistency verification

Before migration apply, rollout, or after restoring a workbook export, run the
read-only consistency check. It validates the exact 21-sheet schema, then
recomputes event assistant coverage and readiness from authoritative event,
assignment, task, and operational-risk inputs. It reports stale derived fields
without changing the workbook.

```bash
.venv/bin/python scripts/verify_consistency.py \
  --input /path/to/workbook-export.json \
  --now 2026-08-08T00:00:00+00:00
```

Use a fixed `--now` value for reproducible migration review. A successful result
is `consistency verification: OK`; failures require review and an
application-mediated correction. The command has no Google credentials and
performs no authoritative writes.

## Phase 0B external verification

These commands report `NOT YET VERIFIED` unless `--live` and the dedicated
resources are configured. The default paths do not make Google writes.

### Google Identity and session

Required environment:

```text
SMOKE_TEST_API_ORIGIN=https://api.example.in
SMOKE_TEST_APP_ORIGIN=https://app.example.in
SMOKE_TEST_GOOGLE_ID_TOKEN=<short-lived GIS ID token>
```

Run:

```bash
.venv/bin/python scripts/smoke_google_identity.py --live
```

The token is supplied through the environment and is never printed by the
script. The API must have `AUTH_MODE=google`, the configured OAuth client ID,
the session secret, and an active matching `Users` row.

The frontend must also be built with the public `VITE_GOOGLE_CLIENT_ID` value
and the deployed API origin. The GIS button hands the ID token to
`POST /auth/exchange`; no Google credential is placed in frontend source or
local application storage.

Sign out calls `POST /auth/logout` with the CSRF cookie, clears authorized
records from the active React state, and closes the account cache through the
normal session teardown path.

### Google Sheets

Required setup:

- enable the Sheets API;
- grant the Cloud Run service identity access to a dedicated test workbook;
- set `SMOKE_TEST_SPREADSHEET_ID`;
- install `backend[google]` and provide Application Default Credentials.

Run:

```bash
.venv/bin/pip install -e 'backend[google]'
.venv/bin/python scripts/smoke_google_sheets.py --live
```

Use only a dedicated test workbook. Do not use the operational workbook for
the smoke write. If `OPERATIONAL_SPREADSHEET_ID` is present in the
environment, the smoke command refuses to run when it matches the test
workbook ID.

### Google Calendar

Required setup:

- enable the Calendar API;
- grant the Cloud Run service identity access to a dedicated test Calendar;
- set `SMOKE_TEST_CALENDAR_ID` and the test timezone;
- install `backend[google]` and provide Application Default Credentials.

Run:

```bash
.venv/bin/python scripts/smoke_google_calendar.py --live
```

The created test event must be deleted or otherwise isolated by the smoke
harness. Calendar remains an outward projection, never operational truth.

### Calendar projection worker

The backend worker processes due `CalendarSyncQueue` rows using the Google
service identity and writes queue/event state only after each provider result.
It is intentionally inert without `--live`:

```bash
VADHIYAR_RUNTIME_MODE=google .venv/bin/python scripts/process_calendar_queue.py
VADHIYAR_RUNTIME_MODE=google .venv/bin/python scripts/process_calendar_queue.py --live
```

The first command reports `NOT YET VERIFIED`; the second requires production
settings, ADC, access to the operational workbook, and the configured
Calendar. The worker uses a deterministic system audit actor and never
exposes Google credentials to the browser.

### Deployment

GitHub Pages requires the repository Pages source to be GitHub Actions plus the
public build variables documented in `infra/github/README.md`.

Cloud Run requires Python 3.12, a dedicated least-privilege service identity,
Secret Manager-backed configuration, HTTPS origins, secure session cookies,
and a production Google auth/repository composition. Never set
`VADHIYAR_RUNTIME_MODE=local` in Cloud Run; set `ENVIRONMENT=production`
explicitly so readiness and configuration validation use production rules.

The deployment smoke is:

```bash
gcloud run deploy vadhiyar-calendar-api --source . --region REGION --max 1 --concurrency 1
curl -fsS https://api.example.in/api/v1/health/live
```

Live deployment, Sheets mutation, Calendar projection, and GIS verification
remain `NOT YET VERIFIED` until those external prerequisites exist.

## Browser-only pilot verification

The serverless pilot uses the static frontend, `drive.file`, Google Picker, and
three private encrypted Drive files. No passphrase, OAuth token, private key,
or client data is configured in GitHub Pages.

Local smoke:

```bash
cd frontend
npm run test:e2e
```

Two-account manual smoke, using demo records only:

1. Set the OAuth web client JavaScript origins to the exact local or Pages
   origin, keep both pilot accounts as test users, and set the restricted
   Picker key as `VITE_GOOGLE_PICKER_API_KEY`.
2. As admin, connect Drive, create or unlock the encrypted master, and create
   a projection. The app creates a separate request channel and shares it as
   writer with the named assistant.
3. As assistant, sign in with the named account. Select the projection and
   request channel through Google Picker. Directly typing a shared file ID is
   not a supported access path under `drive.file`.
4. Unlock the projection with the out-of-band passphrase. Confirm only an
   assigned ceremony. Airplane mode should leave a pending IndexedDB request.
5. Reconnect, submit the encrypted request, then as admin decrypt the request
   channel, approve or reject explicitly, and publish a refreshed projection.
6. Repeat the same request ID, change the assignment version, use a wrong
   passphrase, and remove the assistant Drive permission. Record each outcome.

### Lost admin device recovery

The browser-only pilot does not escrow the workspace passphrase, workspace
key, request private key, or projection key. The browser stores only encrypted
key material and workspace/file metadata in local storage. Losing the admin
device therefore does not expose those secrets, but it also does not provide
automatic key recovery.

Recovery is possible only when the admin still has all of the following:

1. the master-file ID (or an authorized Drive Picker path to the same file);
2. the original workspace passphrase; and
3. the Google account permission needed to read the master file.

The current pilot UI can unlock a workspace from its locally stored workspace
metadata. If that metadata was lost with the device, the owner must preserve
the master-file ID and salt metadata separately or treat the workspace as
unrecoverable and create a new workspace. Do not delete the old master until
the new workspace has been verified. Reissue assistant projections and request
channels after recovery; never copy browser local storage or private keys into
GitHub, email, or an unencrypted file.

This limitation is an explicit pilot constraint. A future recovery feature
must add an audited, encrypted admin-key backup/rebind flow before claiming
device-loss recovery.

Treat the pilot as single-admin and single-writer for each request channel. A
writable encrypted Drive file does not provide append serialization or sender
authentication. If two assistant devices write the same channel, reconcile the
latest file before approving anything; never assume a successful Drive write
means the request was durably observed.

Projection expiry and revocation deny new access. They cannot erase data
already downloaded or viewed offline. Record this limitation in pilot evidence
and use key rotation/reissue when access must be withdrawn.

### Pilot recovery decisions

- A forgotten passphrase is not recoverable by the application. Create a new
  projection/request channel and distribute a new passphrase out of band.
- A deleted or inaccessible Drive file must be reselected or recreated by the
  admin. Do not substitute an arbitrary file ID.
- A revoked or expired assistant must be denied new reads, have the local
  projection cache locked, and receive a newly issued projection only after an
  explicit authorization decision.
- If a request write returns `WRITE_OUTCOME_UNKNOWN`, do not submit it again
  blindly. Re-read/reconcile the request channel first; request IDs make a
  confirmed replay idempotent.

The local Playwright smoke is `PROVEN` for the static shell and secret-output
checks. The Google OAuth, Picker, Drive ACL, offline two-account workflow, and
revocation cases remain `READY TO TEST WHEN EXTERNAL SETUP EXISTS` until a
manual run records them against the dedicated pilot accounts.

## Failure boundaries

- A Google API failure must not remove or rewrite authoritative local/domain
  state.
- A Sheets version conflict is a technical concurrency failure; operational
  overlap warnings remain domain records.
- A pending browser mutation stays in IndexedDB until a canonical response is
  applied or the item is marked `NEEDS_REVIEW`.
- Never report an outreach launch as delivery or successful contact.
