# Detailed Pending Task List

**Date:** 2026-12-14  
**Repository:** Vadhiyar Calendar / Purohit Coordination Hub  
**Validated commit:** `80c908b`
**Purpose:** single execution checklist for moving from a green local repository to a verified pilot and then to the complete v1.2 product.

**Current product decision:** proceed with the browser-only pilot. The owner
reports that the two-account Google flow has already been tested. The remaining
pilot work is evidence capture, deployment confirmation, safeguards, and
limited-user observation—not full v1.2 implementation.

## Current position

```text
LOCAL FOUNDATION
  ├─ frontend lint/typecheck/unit/build ............ DONE
  ├─ backend + contract tests ...................... DONE
  ├─ browser E2E ................................... DONE
  ├─ contract/schema validation .................... DONE
  ├─ Panchangam UI + 10-year local cache ........... DONE
  └─ external Google/deployment proof .............. PENDING

NEXT GATE
  browser-only pilot live loop
        │
        ▼
  two-account Google smoke + recovery/revocation
        │
        ▼
  limited-user pilot
        │
        ▼
  resume full v1.2 backend/Sheets roadmap
```

The repository is locally green. “Done” below means implemented and locally
tested; it does not mean verified against real Google accounts, Drive files,
Cloud Run, Sheets, Calendar, or GitHub Pages.

## Priority and state legend

```text
[DONE]       implemented and covered by local evidence
[READY]      code/harness exists; external setup is required
[REPORTED]   owner reports completion; reproducible evidence still needs recording
[PENDING]    implementation or verification remains
[BLOCKED]    cannot complete until the named external input exists
[DEFERRED]   explicitly outside the current pilot scope
```

## Critical path to pilot review

```text
Google OAuth test users + exact origins
              │
              ▼
      real admin sign-in
              │
              ▼
  encrypted master + projection files
              │
              ├──────────────► Drive ACL verification
              │
              ▼
    assistant projection unlock
              │
              ▼
 assistant Today/This Week uses projection
              │
              ▼
 offline request → reconnect → admin review
              │
              ▼
       projection refresh + revocation
              │
              ▼
       GitHub Pages pilot release
```

### P0 — Finish the browser-only pilot

#### P0.0 Pilot safety foundations

- [x] Document browser-pilot trust boundaries, invariants, and offline
  revocation limitations in `docs/31_PILOT_THREAT_MODEL.md`.
- [x] Add local access-context validation for workspace, active assistant,
  recipient, authorization version, and expiry.
- [x] Bind request-channel metadata to the named assistant and workspace.
- [x] Bind the request channel to the canonical public-key fingerprint and
  reject tampered outer request IDs or malformed channel records.
- [x] Constrain request-channel write concurrency to one named assistant/writer
  and surface unknown write outcomes.

#### P0.1 Live admin review loop

- [x] Load the encrypted admin master and request-channel files through the
  existing Drive/Picker path.
- [x] Wire `PilotAdminReview` to display pending assistant requests from the
  live request channel.
- [x] Approve, reject, stale, duplicate, and revoked requests through the
  encrypted request protocol.
- [x] Persist approved decisions and publish refreshed projection metadata.
- [x] Add a visible decision result and projection-pending retry state.
- [x] Verify duplicate request IDs do not create duplicate decisions.

Current implementation note: request encryption, binding validation, idempotent
append, admin Drive read/review/publish wiring, and projection-pending error
handling are implemented. Real-account evidence remains pending; the local
approval-loop test now verifies that replaying a request produces a duplicate
status without a second projection publication.

The reusable local seam `reviewAndPublishPilotRequest` now proves approval,
assignment-version advancement, and refreshed projection publication together
with a fake file store. It does not claim live Google Drive evidence.

**Exit evidence:** a real request goes from assistant device to admin review
and produces one authoritative decision.

#### P0.2 Connect projection data to operational screens

- [x] Use the unlocked assistant projection as the source for Today and This
  Week when the user is an assistant.
- [x] Keep assistant-visible fields limited to the approved projection.
- [x] Keep admin screens on the admin master view.
- [x] Ensure projection expiry or authorization-version mismatch clears the
  operational cache and returns the user to unlock/reconnect.
- [x] Add E2E coverage for projection data appearing in Today and This Week.
- [x] Prevent fixture/cache refreshes from overwriting an active unlocked
  projection during the browser session.

Current implementation note: projection bootstrap now replaces and locks the
full authorized cache safely, and an unlocked projection now feeds the active
Today/This Week/Home state through the browser session. Narrow-device E2E for
projection data and local projection-lock screen reset pass; a live metadata
expiry/revocation rehearsal remains pending.

#### P0.6 Hardening code completed in this iteration

- [x] Explicit assistant event, assignment, task, client, contact, colleague,
  and series allowlists.
- [x] Atomic replacement and cache locking cover every populated projection
  store, including contacts and event series.
- [x] Local tests cover projection leakage, stale generation replacement,
  identity binding, and ambiguous request writes.
- [x] Local approval-loop seam covers one request → one decision → refreshed
  projection publication.
- [x] Assistant request-channel selection validates purpose, workspace,
  assistant, recipient, and single-writer metadata before use.
- [x] Malformed encrypted envelopes produce a stable recovery error and guide
  the user to reselect the dedicated pilot file.
- [x] Malformed projection metadata is rejected before any IndexedDB mutation
  with a stable validation error.
- [x] Built-asset audit script added and current candidate build scanned.
- [x] CI now runs the built-asset audit after the frontend build.

Validation evidence for this iteration: contract validator passed; backend and
contract tests passed (310); frontend lint/typecheck passed; frontend tests
passed (183); Playwright passed (11, including projection-to-Today); production
build and asset audit passed.
The build reports a known 8.2 MB raw Vakya Panchangam chunk and needs a later
split/lazy-load decision.

Performance decision for this pilot: the Vakya export is already isolated in a
separate lazy-loaded chunk and measures about 450 KB gzip. Keep it separate so
the normal deployed pilot shell does not download it until the local/source
cache path needs it; revisit finer row-level splitting after pilot observation.

Vitest file execution is serialized because the Dexie/fake-indexeddb tests use
shared browser-like globals; this removes cross-file cache teardown flakiness.

```text
Admin master ──publish──► assistant projection
                              │
                              ▼
                        Dexie cache
                              │
                              ▼
                     Today / This Week
```

#### P0.3 Real two-account smoke

**Status:** `[REPORTED]` owner reports that this has been tested with two Google
accounts. Before calling the pilot operationally ready, record the exact date,
accounts/roles (without storing tokens), deployed origin, result, and any
known deviations in the operations runbook.

- [ ] Admin account signs in through GIS.
- [ ] Assistant test account signs in through GIS.
- [ ] Admin creates/unlocks the master file.
- [ ] Admin creates and shares a read-only assistant projection.
- [ ] Assistant unlocks the projection with the correct passphrase.
- [ ] Assistant cannot open the master file.
- [ ] Assistant can write only to the request channel.
- [ ] Assistant queues an assignment-confirmation request while offline.
- [ ] Reconnect uploads exactly one request.
- [ ] Admin approves the request.
- [ ] Assistant receives the refreshed projection.
- [ ] Replay the same request and verify idempotent handling.
- [ ] Submit stale-version request and verify `STALE`, not `VERSION_CONFLICT`
  misuse.
- [ ] Test wrong passphrase, expired projection, deleted file, and revoked
  assistant behavior.

**Status:** `[READY]` harnesses and local E2E exist; `[BLOCKED]` real accounts,
Drive files, and deployed origins are required.

Evidence templates are ready at:

- `docs/pilot-evidence/2026-12-14-live-acceptance.md`
- `docs/pilot-evidence/2026-12-14-pilot-review.md`

#### P0.4 Deploy the static pilot

- [x] Add a discoverable `.github/workflows/pages.yml` GitHub Actions deployment
  workflow; configuring the repository Pages source remains an owner action.
- [x] Set only public frontend configuration:
  `VITE_GOOGLE_CLIENT_ID` and restricted Picker API key.
- [x] Confirm no passphrase, token, private key, master data, or secret enters
  the built assets.
- [ ] Add the exact Pages origin to OAuth JavaScript origins.
- [ ] Restrict the Picker API key to the exact Pages origin and required API.
- [x] Publish the frontend and record the deployed commit.
- [ ] Run the two-account smoke against the deployed origin.

Deployment evidence: Pages is live at
`https://mrgkumar.github.io/vadhiyar-calendar/`; workflow run `50590968583`
passed lint, typecheck, unit tests, build, asset audit, artifact upload, and
deployment for commit `3112b9c`. The root HTML and JavaScript asset returned
HTTP 200 in a post-deployment smoke check.

#### P0.5 Recovery and operations

- [x] Document lost passphrase recovery without claiming passphrase recovery
  is technically possible when it is not.
- [x] Document lost admin device recovery and the current no-escrow limitation;
  an audited encrypted key-backup/rebind flow remains future work.
- [x] Document deleted master/projection/request file recovery.
- [x] Document projection expiry and re-publication.
- [x] Document assistant revocation and cache clearing.
- [ ] Record all live smoke results in `docs/24_OPERATIONS_RUNBOOK.md`.

## P1 — Complete the v1.2 product behind the pilot boundary

```text
Authoritative Sheets
        │
        ├─► typed repository + audit + processed requests
        │
        ├─► domain services
        │       ├─► readiness / coverage
        │       ├─► operational conflicts
        │       └─► recurrence / Panchangam
        │
        ├─► cursor deltas / tombstones
        │
        └─► Calendar projection queue
```

### P1.1 Google Sheets repository and production datastore path

- [ ] Provision a dedicated least-privilege Cloud Run service identity.
- [ ] Grant it access to a dedicated test workbook first.
- [ ] Run live workbook bootstrap against the exact 21-sheet schema.
- [ ] Run live schema verification: worksheet names, column order, duplicate
  IDs, enum values, JSON fields, foreign keys, and active uniqueness.
- [ ] Verify batched reads/writes and UUID/timestamp handling.
- [ ] Verify `AuditLog`, `ProcessedRequests`, `SyncChanges`, and tombstones.
- [ ] Perform backup and restore rehearsal with a dedicated workbook.
- [ ] Verify service identity, not browser/user OAuth, performs Sheets access.

### P1.2 Authentication and authorization

- [ ] Deploy `/auth/exchange` behind HTTPS.
- [ ] Verify Google ID tokens server-side.
- [ ] Verify secure session cookie and CSRF behavior on the real origin.
- [ ] Verify Users-directory lookup and inactive-user denial.
- [ ] Verify assistant least-privilege field projection.
- [ ] Verify authorization changes produce cache revocation/tombstones.
- [ ] Verify audit actor and authorization-version behavior.

### P1.3 Core domain behavior

- [ ] Complete authoritative CRUD for clients, contacts, important dates,
  colleagues, contacts, event types, events, assignments, and tasks.
- [ ] Enforce client creation rule: display/family name plus usable phone.
- [ ] Keep lifecycle, client confirmation, coverage, readiness, tasks, risks,
  and Calendar state separate.
- [ ] Implement derived coverage and readiness reason codes/explanations.
- [ ] Implement operational risk records separately from `VERSION_CONFLICT`.
- [ ] Verify suggestions never mutate authoritative records.
- [ ] Verify OutreachLog means “communication launched”, not delivery.

### P1.4 Cache, delta sync, and offline mutation hardening

- [ ] Bootstrap authorized initial dataset from the authoritative source.
- [ ] Apply cursor-based deltas only after local validation.
- [ ] Apply tombstones and authorization revocations.
- [ ] Preserve dataset-generation partitioning.
- [ ] Verify outbox idempotency, retries, backoff, and multi-tab leases.
- [ ] Verify optimistic updates roll back correctly on rejection.
- [ ] Verify version conflicts become reviewable UI states.
- [ ] Add freshness, storage, reset, and “last synchronized” indicators.

### P1.5 Calendar projection

- [ ] Provision a dedicated test Calendar.
- [ ] Run create/update/delete projection smoke.
- [ ] Verify deterministic event IDs and idempotent retries.
- [ ] Verify Calendar failures remain in `CalendarSyncQueue`.
- [ ] Verify Calendar is never read as operational truth.
- [ ] Add admin retry and projection-status review.

### P1.6 Panchangam and recurrence

- [ ] Complete curated Vakya import preview/apply/verify against a controlled
  source export.
- [ ] Confirm source corrections and explicit overrides.
- [ ] Preserve historical completed occurrences when source data changes.
- [ ] Implement idempotent recurrence generation for the three MVP source
  modes: Amavasya, Nakshatra, and Tithi.
- [ ] Preserve one-off occurrence overrides during regeneration.
- [ ] Require reconciliation preview before destructive rule/source changes.
- [ ] Show `Series Health` for source gaps, stale coverage, or no generated
  future occurrence.
- [ ] Complete purpose-gated ritual profile capture for gotra, pravara, Janma
  Nakshatra/Rashi, and prior annual observance.
- [ ] Add profile-approved ritual windows and priest availability/travel-buffer
  checks.

### P1.7 Forms intake and migration

- [ ] Configure protected Google Forms source metadata.
- [ ] Implement list/detail/import/review/reject/promote workflow.
- [ ] Add legacy migration normalization and duplicate detection.
- [ ] Ensure dry run performs zero authoritative writes.
- [ ] Require explicit APPLY after review.
- [ ] Verify imported incomplete records remain `INCOMPLETE` and enter review.
- [ ] Verify migration output and audit records.

## P2 — Pilot hardening and release quality

```text
Functional proof
      │
      ▼
Security review ──► accessibility review ──► recovery drill
      │                    │                      │
      └──────────────► limited-user pilot ◄──────┘
                              │
                              ▼
                      go / no-go decision
```

- [ ] Add production CSP and security headers.
- [ ] Verify secret scanning and built-asset inspection.
- [ ] Add structured production logs and correlation IDs.
- [ ] Add quota/backoff monitoring.
- [ ] Add failure-injection tests for Drive, auth, projection, and outbox.
- [ ] Run keyboard, screen-reader, contrast, and mobile accessibility audit.
- [ ] Review the 8.2 MB raw Vakya data chunk and decide whether to split it by
  year/profile or lazy-load it without weakening cache-first behavior.
- [ ] Test low-bandwidth first load and subsequent cache-only load.
- [ ] Run backup/restore and revocation drills.
- [ ] Observe 2–3 real users for approximately two weeks.
- [ ] Record missed confirmations, false-positive risks, recurrence/source
  issues, manual workarounds, and confusing mobile flows.

## P3 — Explicitly deferred

- [ ] Full configurable client-field framework.
- [ ] Full event-template/workflow engine.
- [ ] Rich ritual checklist engine.
- [ ] Numeric readiness percentage.
- [ ] Rich communication history or WhatsApp Business API.
- [ ] Live route optimization.
- [ ] Automatic conflict resolution.
- [ ] Payments, invoices, and assistant payouts.
- [ ] Advanced BI/analytics.
- [ ] Horoscope/compatibility features.

## Ownership and required inputs

```text
Developer                    User / Google admin                 Joint
─────────                    ───────────────────                 ─────
Code + tests                 OAuth test users                    smoke run
Drive protocol wiring        Pages origin                         ACL review
Deployment manifests         test workbook/calendar               recovery drill
Runbook updates               Cloud project permissions             go/no-go
```

The next user-provided inputs are the deployed GitHub Pages URL, the exact
Google test-user accounts, permission to use a dedicated test workbook and
Calendar, and confirmation that the two-account smoke may be run. No production
client data is needed for this task.

## Definition of pilot-ready

```text
P0 code complete
    + real two-account smoke passed
    + ACL/revocation/recovery evidence recorded
    + GitHub Pages deployed
    + no frontend secrets
    + pilot runbook complete
                 │
                 ▼
             PILOT READY
```

Pilot-ready does not mean full v1.2 complete. Full v1.2 additionally requires
the authoritative Sheets/backend, Calendar projection, recurrence, Forms,
migration, and hardening phases above.
