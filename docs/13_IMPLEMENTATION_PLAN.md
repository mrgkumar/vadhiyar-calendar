# Implementation Plan

## Phase 0 — External integration spikes
1. Google Sign-In on GitHub Pages.
2. Credential exchange with Cloud Run.
3. Same-site session cookie through real custom subdomains.
4. Cloud Run service identity reads/writes a test Sheet.
5. Cloud Run creates/updates a test Calendar event.
6. IndexedDB bootstrap + delta proof.
7. GitHub Actions deployment.

**Exit:** each external assumption has reproducible smoke evidence.

## Phase 1 — Repository foundation
Monorepo, frontend/backend skeleton, lint/format/type checks, CI, environment configuration, health endpoints, routing shell, fictional fixtures and deployment scaffolds.

## Phase 2 — Sheets schema/repository
Workbook bootstrap/validator, typed row mappers, batched repository, UUID/timestamps, SystemState, AuditLog, ProcessedRequests, SyncChanges, seed EventTypes/ConflictRules, backup/migration scaffolding.

## Phase 3 — Authentication/authorization
GIS, `/auth/exchange`, secure session, CSRF/origin, Users lookup, role projections and tests.

## Phase 4 — Core domain
Clients/contacts/dates, colleagues/contacts, event types, events, assignments, polymorphic tasks, lifecycle/client confirmation, derived coverage/readiness/reasons, material-change behavior, version checks.

## Phase 5 — Local cache/delta
Dexie schema, bootstrap, summaries/details, cursor/deltas, tombstones/revocations, reset/dataset generation and freshness/storage UI.

## Phase 6 — Offline mutations
Optimistic state, outbox, retry/idempotency, VERSION_CONFLICT review and BroadcastChannel multi-tab coordination.

## Phase 7A — Calendar projection
CalendarSyncQueue, retry, projection status and admin retry.

## Phase 7B — Operational risk engine
ConflictRules, deterministic fingerprints, overlap/buffer/coverage checks, DetectedConflicts, recalc triggers and explanation.

## Phase 7C — Panchangam + recurrence
Source importer/preview, normalized PanchangamDates, Gregorian modes, Amavasya/Nakshatra/Tithi, horizon, provenance/override, reconciliation and Series Health.

## Phase 8 — Mobile UX
Lead Command Center/Smart Daily Brief/Needs Attention/Next Up/Split Focus; assistant assigned-first Home; Home/Today/This Week/Clients/More; Compact Field Mode; detail states; filters/freshness.

## Phase 8B — Communication/follow-up
WhatsApp/call/email, map/copy/share, OutreachLog, last-outreach summary and create-follow-up.

## Phase 8C — Forms intake
Source configuration, manual protected import, IntakeRequests, review/reject/promote.

## Phase 9 — Migration/hardening
Legacy data preview/apply/verify, backups/restore, quota/load, security/CSP, logs, failure injection, accessibility and runbook.

## Phase 10 — Pilot
2–3 real users for roughly two weeks; observe missed confirmations, false-positive warnings, repeated manual work, recurrence/source issues, confusing mobile flows and offline/sync behavior.

## Delivery rule
Each phase includes implementation, tests, docs/contracts, exact commands/results, external setup and exit criteria. Do not jump to UI polish before foundational integrations/security/contracts are proven.
