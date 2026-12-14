# Release Status and Pending Work

**Date:** 2026-12-14
**Repository:** Vadhiyar Calendar / Purohit Coordination Hub  
**Current branch:** `serverless-pilot-completion`  
**Latest implementation commit:** `f91b5ff` (`fix: stabilize CI contract and browser checks`)

The maintained execution checklist is [`docs/30_DETAILED_PENDING_TASKLIST.md`](30_DETAILED_PENDING_TASKLIST.md).

## Executive status

The repository has a tested browser-only serverless pilot foundation. The static
frontend, encrypted Drive-file contracts, local cache/outbox primitives, role
projections, request encryption, and mobile-first shell are implemented.

The project is being taken forward as a **controlled browser-only pilot**. The
owner reports that the two-account Google OAuth/Drive flow has been tested. The
remaining work is to record reproducible evidence, confirm the deployed origin
and ACL safeguards, and observe a limited pilot. This does not claim that every
full v1.2 Sheets/backend integration has been verified.

The browser-only implementation is an accepted pilot overlay. It is not a
claim that the complete v1.2 Sheets + FastAPI + Cloud Run architecture has been
replaced or fully implemented.

## Validation evidence

The following checks passed after the UI refinement:

```text
frontend lint                 PASS
frontend typecheck            PASS
frontend unit/integration tests 168 passed / 168
frontend Playwright E2E       10 passed / 10
frontend production build     PASS
git diff --check              PASS
```

Earlier foundation validation also passed:

```text
backend + contract tests       310 passed
contract validator             OK (46 requirements, 21 worksheets, 47 paths)
```

These are local/repository checks. They do not prove external Google
integration.

## Serverless pilot status

### Implemented locally

- Static React + TypeScript + Vite application shell.
- GitHub Pages deployment scaffold.
- Google Identity and Drive/Picker integration seams.
- Encrypted admin master, assistant projection, and request-channel formats.
- AES-GCM workspace encryption and RSA-OAEP request wrapping.
- Assistant least-privilege projection shape.
- Dexie cache schema and local fixture rendering.
- Offline assistant request outbox.
- Idempotent request review/domain decisions for approve, reject, stale,
  duplicate, and revoked cases.
- Projection expiry, authorization-version checks, and local cache locking.
- Mobile-first Home, Today, This Week, Clients, and More shell.
- Local test and E2E coverage.

### Still required before pilot launch

1. Wire the admin review component to the live Drive request file and encrypted
   master file.
2. Wire approved master changes to projection refresh/publication.
3. Connect unlocked assistant projection data to the main Today and This Week
   operational views instead of only bootstrapping a separate Dexie database.
4. Publish the frontend to GitHub Pages with only public configuration:
   OAuth client ID and restricted Picker API key.
5. Confirm the exact GitHub Pages origin in the Google OAuth client and Picker
   API-key restrictions.
6. Record the already-tested two-account smoke test using demo records:
   sign-in, projection unlock, request-channel selection, assignment
   confirmation, airplane-mode queueing, reconnect, admin review, projection
   refresh, duplicate request, stale version, wrong passphrase, and revocation.
7. Confirm Drive ACL guarantees:
   - assistant cannot read the master;
   - assistant cannot write the projection;
   - assistant can write only the request channel;
   - admin remains the only authoritative writer during the pilot.
8. Document recovery for a lost passphrase, lost admin device, deleted Drive
   file, expired projection, and revoked assistant.
9. Record the external smoke results in the operations runbook.

Candidate-date suggestions now accept optional priest availability boundaries
and a conservative travel buffer. The result remains non-authoritative and
explains when the approved source window cannot fit the scheduling context.

The normalized Panchangam contract also supports source-provided Durmuhurtham,
Varjyam, and Abhijit windows only when they are explicitly profile-scoped and
explained; missing or unscoped windows remain empty.

The Panchangam implementation now also persists a purpose-gated family ritual
profile on Clients, with contract/schema/model/cache coverage. Remaining
profile work is the ritual-specific capture workflow: only ask for gotra,
pravara, Janma Nakshatra/Rashi, or a previous annual observance when the
selected ritual requires those fields.

The detailed manual procedure is in
[`docs/24_OPERATIONS_RUNBOOK.md`](24_OPERATIONS_RUNBOOK.md), under
“Browser-only pilot verification”.

## Full v1.2 product backlog

These remain outside the current serverless pilot:

- authoritative production data model and full CRUD across clients, contacts,
  colleagues, events, assignments, tasks, and intake;
- complete cache bootstrap from authoritative data, cursor deltas, tombstones,
  revocations, and freshness/storage controls;
- production authentication and authorization management;
- Google Sheets repository, workbook bootstrap, schema verification against live
  data, audit log, processed-request ledger, and backups;
- Google Calendar projection and retry operations;
- operational conflict detection and readiness calculation engines;
- later Panchangam enhancements beyond the implemented MVP: full Muhurta rule
  packs, festival calendars, additional observance rule packs, multilingual
  display, candidate comparison/share views, and additional traditions after
  ADR review;
- Google Forms intake review/reject/promote workflow;
- legacy migration preview/apply/verify tooling;
- production security headers/CSP, observability, quotas, failure injection,
  accessibility audit, and recovery drills;
- limited-user pilot observation and acceptance over roughly two weeks.

The written sequence remains in
[`docs/13_IMPLEMENTATION_PLAN.md`](13_IMPLEMENTATION_PLAN.md).

The detailed Panchangam requirements are tracked in
[`docs/29_PANCHANGAM_PRODUCT_TASKLIST.md`](29_PANCHANGAM_PRODUCT_TASKLIST.md).

## Vakya Panchangam reuse assessment

### Repository inspected

```text
/home/ganesh/Documents/Research/vakiya_panchangam
```

The repository identifies the following as canonical editable source:

```text
src/**/*.js
tests/**/*.test.js
data/**
```

It contains a reusable Vākya engine and calendar layers, including:

- `src/engine/vakya-v017.js`;
- `src/calendar/panchanga-intervals.js`;
- `src/calendar/day-timeline.js`;
- `src/search/panchanga-search.js`;
- `src/calendar/festival-rules.js`;
- focused runtime, structure, calendar, timeline, and regression tooling.

The source README reports 494 focused cases across 54 focused files. The
repository also contains protected regressions for Tithi, Nakṣatra, multiple
transition dates, and Saṅkrānti.

### Safe integration boundary

The v1.2 calendar hub must not calculate astronomical dates in the browser or
invent an observance date. Its normative flow remains:

```text
curated Panchangam source
        ↓
controlled import / validation
        ↓
PanchangamDates
        ↓
recurrence matcher
        ↓
generated events with provenance
```

Therefore the Vakya implementation may be reused in one of these ways:

1. **Offline source authoring/export:** generate or inspect a curated
   Panchangam export outside the calendar hub, review it, then import the
   approved Gregorian observance dates.
2. **Import validation:** compare an incoming curated source against Vakya
   intervals and protected regression cases without allowing the comparison to
   silently change authoritative dates.
3. **Shared future package:** extract only stable, tested interval/data
   contracts into a separately versioned package after an explicit ADR,
   licensing review, and compatibility tests.

The current plan is **not** to copy the full Vakya astronomical engine into
the frontend or use it as an unreviewed runtime date authority. That would
conflict with the v1.2 requirement that Panchangam dates come from maintained
curated source data.

### Next Panchangam work

The first adapter slice is now implemented in
[`scripts/panchangam/vakya_adapter.mjs`](../scripts/panchangam/vakya_adapter.mjs)
with focused Node tests and a real-source smoke export. The backend import
normalizer also accepts the adapter's physical sheet-column output while
retaining preview, admin authorization, idempotency, and audit behavior.

Completed in this slice:

1. Approved profile/tradition/provenance fields are now part of the
   `PanchangamDates` contract and documentation.
2. Adapter rows require a profile, tradition, and pinned source revision;
   backend import normalization preserves them.
3. Source-provided sunrise/sunset fields are carried through the sheet and
   frontend cache contracts.
4. Vara, Tithi/Nakshatra boundary timestamps, Yoga, Karana, local
   sunrise-to-next-sunrise boundaries, and source audit flags are now carried
   through the adapter, import schema, backend, and frontend cache contracts.
5. Import preview/apply now reports source gaps and coverage ending before the
   365-day horizon. Apply mutations produce the existing authoritative audit
   records; preview remains zero-write.
6. Admin candidate-date search now matches verified curated rows by profile,
   Tithi/Nakshatra/Amavasya conditions and returns explainable, explicitly
   non-authoritative suggestions through the API and More screen.
7. Candidate searches can reference a managed EventType; its structured
   `DefaultRequirements.panchangam` block supplies the approved conditions
   without adding a new worksheet or allowing arbitrary rule execution.
8. The adapter now carries Vakya SolarPeriods provider output for Rahu Kalam,
   Yamagandam, and Gulika Kalam with source/evidence metadata; it does not
   label those windows universally auspicious.

Remaining work:

1. Confirm source corrections, overrides, and historical completed-occurrence
   handling in the reconciliation workflow.
2. Persist family ritual profiles and capture tradition-specific details only
   when the selected ritual requires them.
3. Add profile-approved ritual windows and priest availability/travel-buffer
   checks.

No files in the Vakya repository were modified during this assessment.

## Decision update: integrate Vakya Panchangam

The project will integrate Vakya Panchangam as the Panchangam source pipeline.
This moves Panchangam from a deferred idea to the next implementation stream,
while preserving the v1.2 authority boundary.

The integration will be layered:

```text
Vakya source modules
        ↓
versioned adapter / export boundary
        ↓
curated PanchangamDate records
        ↓
review + provenance validation
        ↓
calendar hub recurrence matcher
        ↓
generated event occurrences
```

The first implementation target is a read-only adapter that produces the MVP
source modes:

```text
PANCHANGAM_AMAVASYA
PANCHANGAM_NAKSHATRA
PANCHANGAM_TITHI
```

The adapter must retain source version, source location/profile, source date,
observance date, matching rule, generation timestamp, and audit/provenance
metadata. It must never silently overwrite approved historical occurrences.

The Vakya engine remains a separately tested dependency boundary. Any generated
date must enter the hub through the curated import/review path before it can
become authoritative. Direct unreviewed browser calculation is not part of the
integration.

## Recommended execution order

### P0 — Finish and verify the serverless pilot

Complete the live Drive review/publish loop, connect the projection cache to
operational screens, deploy GitHub Pages, and perform the two-account smoke.

### P1 — Panchangam adapter and curated import

Use the Vakya repository to implement and test the curated export/import
boundary, then add the approved `PanchangamDates` import path without embedding
unreviewed astronomical calculations into the calendar hub runtime.

### P2 — Pilot hardening

Add recovery, revocation drills, CSP/security review, accessibility review,
backup procedures, and a short real-user observation period.

### P3 — Decide product architecture

After pilot evidence, decide whether to continue the browser-only Drive-file
model for a limited deployment or resume the complete Sheets + backend phases
from the v1.2 implementation plan.

