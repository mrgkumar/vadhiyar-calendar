# Operations and Deployment

## Environments
At minimum local/dev, test/integration and production. Automated tests never use production Sheet/Calendar.

## Domains
Recommended: `app.<domain>` → GitHub Pages and `api.<domain>` → Cloud Run under the same registrable domain.

## Frontend deployment
GitHub Actions: checkout → install pinned deps → lint/type/test → Vite build → GitHub Pages. Frontend config contains public API URL/Google client ID/environment only; no secrets.

## Backend deployment
Test → build container → deploy Cloud Run → health/smoke validation. MVP Cloud Run max instances=1, concurrency=1, one worker until write sequencing is redesigned.

## Backend configuration
Operational Sheet ID, Calendar ID, Google client audience, app origin, session secret material, default timezone, Panchangam source ID/mapping, optional Form source configuration and feature flags. Secrets live in Secret Manager.

## IAM
Dedicated least-privilege service account shared only to required Sheets/Calendar/secrets. Avoid broad Drive permissions.

## Health
`/health/live` is cheap process liveness. `/health/ready` performs bounded/cached dependency/config checks and must not consume Sheets quota per ordinary probe.

## Logging
Structured JSON with timestamp, severity, request ID, action/path, actor/entity IDs where appropriate, duration, external API result and error code. Avoid full sensitive notes/raw Form payload.

## Backups/restore
Backup operational workbook before schema/migration apply. Calendar can be rebuilt. Restore workbook, increment DatasetGeneration if needed, revalidate backend and force clients to bootstrap.

## Schema migration
Backup → validate old schema → plan → apply → verifier → update SchemaVersion → increment DatasetGeneration if cache incompatible → deploy compatible app/backend.

## Retention/compaction
Pilot must define AuditLog, OutreachLog, ProcessedRequests, SyncChanges and rejected/raw Intake retention. When SyncChanges is compacted update MinimumValidCursor.

## Calendar queue
Admin can see pending/retry/failed, last error and retry. Core Event does not depend on Calendar success.

## Panchangam operation
Admin preview → validate coverage/source version → explicit apply → recalculate Series Health → review recurrence reconciliation.

## Forms operation
Pilot defaults to protected manual "Import new responses"; Scheduler can be added after trust is established.

## Incident behavior
- Sheets unavailable: cached reads continue; writes remain pending/transient; no fabrication.
- Calendar unavailable: core writes continue; retry queue.
- Bad Panchangam source: reject import; keep previous valid normalized data.
- Access revoked: backend denies; sync emits REVOKE; local data removed.
- Stale cursor: CURSOR_RESET_REQUIRED and clean bootstrap.
