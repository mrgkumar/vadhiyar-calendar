# Vadhiyar Calendar / Purohit Coordination Hub — Complete Codex Handoff

**Document set:** v1.2-complete  
**Prepared:** 2026-08-07  
**Status:** self-contained authoritative implementation baseline

This directory is the **complete handoff**. Codex does not need v1.0 or v1.1 documents.

It combines the audited custom-PWA engineering architecture, the richer legacy PRD/domain requirements, the reconciled v1.2 state model, the mobile Command Center UX, source-driven Panchangam recurrence, migration, operations, tests, and machine-readable contracts.

## Read order

Read `docs/00_MASTER_HANDOFF.md` through `docs/22_DATA_MIGRATION_AND_BOOTSTRAP.md` in numeric order, then inspect `contracts/` and `ux/vadhiyar_calendar_mobile_mock_v2.html`.

Historical files under `source/legacy_prd/` are product-intent evidence only; the numbered docs and contracts are normative.

## Fixed architecture

```mermaid
flowchart LR
    U[Mobile / Desktop Browser] --> PWA[React + TypeScript + Vite PWA
GitHub Pages]
    PWA <--> IDB[(IndexedDB / Dexie)]
    PWA -->|Google sign-in, then app session| API[FastAPI / Cloud Run]
    API -->|service identity| SHEETS[(Operational Google Sheets)]
    API -->|projection only| CAL[Google Calendar]
    API -->|controlled import| PAN[(Maintained Panchangam Sheet)]
```

### Non-negotiable boundaries

- No browser-direct Google Sheets access.
- No AppSheet as the main application.
- No Apps Script as the primary API.
- No Sheets, Drive, or Calendar OAuth scopes for ordinary app users.
- Google Calendar is never the operational source of truth.
- IndexedDB is the durable browser cache.
- Writes are server-authoritative, idempotent, version-checked, audited, and represented in the change feed.
- Panchangam recurrence uses curated source data; the MVP does not calculate astronomy.

## Domain principle

A ceremony does not have one overloaded status:

```text
Ceremony
├── Lifecycle
├── Client Confirmation
├── Assistant Coverage
├── Readiness
├── Assignments
├── Tasks
├── Operational Risks
└── Calendar / Sync State
```

`CONFIRMED` does not necessarily mean `READY`.

## UX principle

```text
Lead/Admin Home  → Command Center
Assistant Home   → Assigned ceremonies first

Home | Today | This Week | Clients | More
```

Today and This Week use Compact Field Mode: one primary action, no more than two secondary actions, and an explicit reason whenever attention is required.

## Integrity

`MANIFEST.md` enumerates the package. `CHECKSUMS.sha256` hashes every file except itself. `AUDIT_REPORT.md` records the package consistency audit.

Implementation startup, validation, and Phase 0B smoke procedures are in
[`docs/24_OPERATIONS_RUNBOOK.md`](docs/24_OPERATIONS_RUNBOOK.md).
