# Test Strategy

## Layers

- Unit: states, readiness/coverage, conflict rules, recurrence matching, normalization, authorization projections, retry policy.
- Repository: isolated test workbook, exact row mapping, batching, versions, IDs, append-only logs, schema validator.
- API: auth/session/CSRF, authorization, idempotency, VERSION_CONFLICT, mutations, recurrence, risks, intake.
- Frontend: cache-first rendering, filters, role Home, Compact Field Mode, outbox/error states, accessibility.
- E2E: login/bootstrap/offline read/offline mutation/reconnect/assistant confirmation/admin update/revoke/Calendar failure/recurrence/migration preview.

## Security tests

Reject forged/expired/wrong-audience Google credential, inactive user, missing CSRF, assistant unrelated client/event access, assistant editing another assignment, InternalNotes leakage and cross-account cache reuse.

## Cache/sync

Prove cached screen renders with API unavailable; delta cursor applies atomically; cursor does not advance on failure; DELETE/REVOKE remove detail; RESET reboots; repeated delta page is safe; stale DetailVersion hydrates; sync cadence avoids request spam.

## Outbox/idempotency

Same RequestID produces same logical outcome; transient failure retries; validation/auth does not loop; VERSION_CONFLICT requires review; queued mutation survives reload; multiple tabs cannot create duplicate authoritative mutation.

## Domain state matrix

Fixtures must prove independent states including lifecycle CONFIRMED while client PENDING, coverage PENDING or readiness AT_RISK. Test missing location, client follow-up, assignment pending, blocking overdue task, critical operational risk and non-blocking task. Every non-ready fixture asserts reason code + human explanation.

## Material change

Changing confirmed future date/time/location/type increments version, sets client follow-up as specified, recalculates readiness/risks, queues Calendar update and sends no automatic outreach.

## Operational risks

Test assignment overlap, lead overlap, time buffer, coverage gap, deterministic fingerprint/no duplicates, acknowledge/resolve/dismiss and reason/suggested action. Verify VERSION_CONFLICT remains a distinct API/concurrency path.

## Panchangam import

Test header mapping, invalid/missing fields, invalid dates, canonical normalization, ambiguity/duplicates, source version, preview-no-apply and retention of prior valid source after failed new import.

## Recurrence

Test Amavasya, Nakshatra, exact masa+paksha+tithi, idempotent retry, horizon/source coverage, occurrence override, rule reconciliation, no completed-history rewrite and Series Health.

## Forms intake

Test Import creates IntakeRequest only, source-response dedupe, untrusted payload, explicit state-checked promotion, duplicate warning, audit/idempotency.

## Migration

Dry run has zero authoritative writes; duplicate/incomplete handling; explicit apply; verify row counts/foreign keys/enums; rollback procedure exercised in non-production.

## Calendar

Core Event succeeds despite Calendar failure; queue retry later succeeds; repeated create/update is idempotent; external Calendar edit never silently overwrites Event.

## Quota/load

Synthetic modest dataset verifies batching, no N+1 on bootstrap/Today/Week, bounded sync cadence and 429/5xx backoff.

## Release gate

No pilot if security tests fail, cache-first path blocks on API, recurrence duplicates/overwrites override, non-ready lacks explanation, operational/version conflicts are conflated, Panchangam importer accepts ambiguous invalid source, or migration can apply without preview/explicit confirmation.
