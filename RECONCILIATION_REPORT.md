# v1.2 Reconciliation Report

## Purpose

The v1.1 audit reconciled the short product brief against the chosen custom GitHub Pages architecture. The older PRD contains materially richer domain requirements that were not represented in that source brief. This v1.2 overlay reconciles those requirements without undoing the stronger engineering decisions already present in v1.1.

## Decision summary

| Legacy PRD concept | v1.2 decision |
|---|---|
| AppSheet is required | **Superseded.** Keep GitHub Pages PWA + Cloud Run API. |
| Mobile-first | **Retained and strengthened.** |
| Separate lifecycle/readiness/confirmation | **MVP.** Model explicitly. |
| Smart Daily Brief | **MVP.** Lead Command Center. |
| Admin Insights | **MVP, operational only.** No heavy analytics platform. |
| Conflict detection | **MVP.** Explainable warnings, not automatic repair. |
| Suggested next actions | **MVP.** Recommendations remain non-authoritative until acted on. |
| Tasks linked to several entity types | **MVP.** Use polymorphic task target. |
| `WAITING` task state | **MVP.** Restored. |
| Automatic outreach timestamp | **MVP, limited.** Log action launch, not communication success. |
| Panchangam-aware recurrence | **MVP, source-driven.** No astronomy engine. |
| Series Health | **MVP.** Missing future generation becomes visible risk. |
| Last Sync / Last Calculated | **MVP.** Required freshness transparency. |
| Initial migration/import utility | **MVP rollout capability.** Dry-run + explicit apply. |
| Arbitrary configurable client fields | Deferred. |
| Full template engine | Deferred. |
| Numeric readiness score | Deferred; use explainable categories. |
| Rich communications CRM | Deferred. |
| Route optimization | Deferred. |
| Automatic conflict resolution | Deferred. |

## Fixed architecture decisions preserved

- React + TypeScript + Vite frontend.
- GitHub Pages deployment.
- Python 3.12 + FastAPI backend on Cloud Run.
- Google Sheets accessed only by backend service identity.
- Google Calendar is an outward projection.
- Google Identity Services is used for identity only.
- IndexedDB/Dexie is the durable browser cache.
- Cache-first screen rendering and cursor-based delta sync.
- Offline mutation outbox.
- Server-authoritative writes.
- UUID primary keys.
- Record versions and optimistic concurrency.
- Idempotency keys.
- Audit log and sync-change feed.
- Quarantined Google Forms intake.

## State-model reconciliation

The legacy PRD used vocabulary such as `Pending Confirmation` and `Changed` as ceremony lifecycle labels while also stating that confirmation/readiness must be separate. v1.2 resolves the contradiction.

```text
Ceremony
├── LifecycleStatus
├── ClientConfirmationStatus
├── AssistantCoverageStatus   [derived]
├── ReadinessStatus           [derived]
├── Tasks
├── DetectedConflicts
└── CalendarSyncStatus
```

`Changed` is not a lifecycle. A material change creates:
- recalculation,
- an explainable attention reason,
- re-confirmation when applicable,
- Calendar projection update,
- optional suggested follow-up.

## Conflict terminology

Two unrelated concepts must remain distinct:

```text
VERSION_CONFLICT
    concurrency / optimistic locking failure

DETECTED_OPERATIONAL_CONFLICT
    schedule, assignment, coverage, or travel-buffer risk
```

The API and UI must never display the generic word `Conflict` without context.

## Recurrence reconciliation

The old PRD's source-driven Panchangam approach is accepted for MVP.

Supported modes:

- `NONE`
- `GREGORIAN_MONTHLY_DAY`
- `GREGORIAN_ANNUAL_DATE`
- `CUSTOM_INTERVAL`
- `PANCHANGAM_AMAVASYA`
- `PANCHANGAM_NAKSHATRA`
- `PANCHANGAM_TITHI`

Panchangam dates are imported from a maintained Google Sheet into a protected normalized reference worksheet. The generator does not infer astronomical boundaries.

## UX reconciliation

The latest Command Center mock is promoted from exploratory design into a normative UX direction:

```text
Lead/Admin Home
├── Smart Daily Brief
├── Needs Attention
├── Next Up
└── Split Focus
    ├── Admin Insights
    └── Review Queue

Assistant Home
└── Assigned ceremonies first
```

Rows in Today / This Week:
- compact, information-dense;
- one primary action;
- no more than two secondary actions;
- one dominant state badge;
- explicit “why this needs attention” text when not ready.

## Data migration

MVP rollout includes a one-time/importable path for:
- current clients,
- active purohits,
- next 30–90 days of ceremony pipeline,
- important recurring families/series.

Incomplete imported records are allowed when explicitly marked `INCOMPLETE`; they must appear in the review queue rather than silently becoming “ready”.

## Compatibility approach

The v1.2 schema is intentionally allowed to be a schema-version bump. Codex must implement migration tooling rather than preserve ambiguous v1.1 columns forever.

Key v1.1 → v1.2 mappings:

| v1.1 | v1.2 |
|---|---|
| `Events.Status` | `Events.LifecycleStatus` |
| `AssignmentStatus=ACCEPTED` | `CONFIRMED` |
| `AssignmentStatus=DECLINED` | `UNAVAILABLE` |
| task `EventID` only | `RelatedEntityType + RelatedEntityID` |
| no readiness columns | derived readiness columns |
| no client confirmation column | explicit client confirmation |
| no Panchangam table | normalized `PanchangamDates` |
| generic recurrence only | Gregorian + supported Panchangam modes |
