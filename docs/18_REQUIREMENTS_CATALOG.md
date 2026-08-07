# Requirements Catalog — v1.2

This is the normative MVP functional checklist for the complete v1.2 implementation baseline.

## Actors
- **ADMIN** — lead purohit or delegated administrator.
- **ASSISTANT** — collaborating purohit linked to a colleague record.
- **INTAKE SUBMITTER** — person using a Google Form without application access.

## State-model rule

A ceremony does not have one overloaded “status”.

```text
Lifecycle
Client Confirmation
Assistant Coverage
Readiness
Tasks
Operational Risks
Calendar Sync
```

Each dimension has its own enum and ownership/derivation rules.

## Mandatory fields

### New client
Required:
- display or family name;
- at least one phone;
- record state.

### New tentative/inquiry ceremony
Required:
- client;
- event type/title;
- local start date/time;
- timezone;
- lifecycle.

Optional until confirmation:
- end/duration;
- location;
- requirements;
- assignments.

### Confirming a ceremony
Additionally require:
- valid duration/end;
- location or explicit `LocationPending=TRUE`;
- Calendar projection decision;
- explicit assistant coverage requirement (`NOT_REQUIRED` allowed only through an admin acknowledgement or event-type rule).

## Functional requirements

| ID | Requirement | MVP acceptance |
|---|---|---|
| FR-001 | Admin can create, edit, search, view, and archive clients. | CRUD/search/archive tests pass. |
| FR-002 | A client supports multiple phone/email contacts and one primary contact. | Contact normalization and primary uniqueness tests pass. |
| FR-003 | Client address, map link, preferred language/channel, notes, family context, and ceremony history are supported. | Admin detail and history fixtures pass. |
| FR-004 | Client important Gregorian annual dates are supported and may link to an event series. | Date persists, is searchable, and linked series resolves. |
| FR-005 | Admin can manage colleagues with role, seniority, area, notes, contacts, and record state. | CRUD and state tests pass. |
| FR-006 | Admin can create and manage one-time ceremonies. | Event appears locally after accepted mutation/sync. |
| FR-007 | Admin can define recurring EventSeries and generate independent occurrences idempotently. | Generation retry creates no duplicates. |
| FR-008 | Events capture time, timezone, location, requirements, notes, lifecycle, client confirmation, derived coverage/readiness, provenance, and Calendar projection state. | Schema/API/role fixtures pass. |
| FR-009 | Multiple assistants can be assigned with roles and individual response states. | Assignment E2E passes. |
| FR-010 | Assistant can update only their own assignment status and own assistant note. | Unauthorized edits return 403. |
| FR-011 | Home, Today, and This Week render from local IndexedDB without a blocking fetch. | Offline/cache-first E2E passes. |
| FR-012 | Lead Command Center shows Smart Daily Brief, Needs Attention, Next Up, tasks, confirmations, operational risks, series health, sync problems, and review queue. | Command Center fixtures cover each attention category. |
| FR-013 | Users can launch WhatsApp, call, email, map, and copy/share actions. | Generated targets/text validated. |
| FR-014 | Tasks may be linked to event/client/assignment/intake or standalone and support OPEN/IN_PROGRESS/WAITING/DONE/CANCELLED. | Task target/status tests pass. |
| FR-015 | Google Calendar receives eligible confirmed-event projections and reminders through the outbox. | Projection/retry integration test passes. |
| FR-016 | Google Forms can submit requests into quarantined IntakeRequests without directly creating core entities. | Import creates no authoritative entity. |
| FR-017 | Admin can review, reject, or promote intake requests. | Promotion is validated, idempotent, audited. |
| FR-018 | Application authorization is driven by active Users and Google sub. | Disabled users cannot establish/use session. |
| FR-019 | Assistant receives only assigned events and minimum relevant client/operational data. | Payload-minimization tests pass. |
| FR-020 | Every accepted mutation creates audit and synchronization evidence. | Integration assertions pass. |
| FR-021 | Every mutation is idempotent and version checked where applicable. | Duplicate retry/version conflict tests pass. |
| FR-022 | Browser reuses cached records and fetches deltas/stale details rather than full data on routine opens. | Network tests confirm no routine full reload. |
| FR-023 | Deletion and access withdrawal propagate as explicit tombstones/revocations. | DELETE/REVOKE E2E passes. |
| FR-024 | Offline mutations survive reload and retry safely when connectivity returns. | Outbox E2E passes. |
| FR-025 | Direct form input/manual sheet edits cannot silently bypass validation/change tracking. | Protection/reconciliation tests pass. |
| FR-026 | Ceremony lifecycle, client confirmation, assistant coverage, and readiness are independent state dimensions. | State combination fixtures prove independence. |
| FR-027 | Assistant coverage is server-derived from coverage requirement, assignments, responses, and relevant assignment risks. | Coverage recomputation tests pass. |
| FR-028 | Readiness is server-derived as NOT_EVALUATED/INCOMPLETE/AT_RISK/READY and every non-ready event exposes reason codes/explanation. | Readiness fixture matrix passes. |
| FR-029 | Material changes to confirmed upcoming events trigger readiness/conflict recalculation, Calendar update, and client follow-up review without automatic messaging. | Material-change integration test passes. |
| FR-030 | Configurable operational conflict rules detect assignment overlap, lead overlap, time-buffer risk, and coverage gaps with explicit reasons. | Rule fixtures produce deterministic warnings. |
| FR-031 | Operational warnings are explainable, acknowledgeable/resolvable/dismissible, and distinct from VERSION_CONFLICT concurrency errors. | API/UI terminology tests pass. |
| FR-032 | The app may suggest next actions from unresolved confirmations/tasks/conflicts/intake/series health, but suggestions never mutate authoritative state until accepted. | Suggestion behavior tests pass. |
| FR-033 | Launching WhatsApp/phone/email may append an idempotent OutreachLog entry that records launch only, not delivery/contact success. | Outreach tests pass. |
| FR-034 | Admin can import and validate a maintained Panchangam source into normalized protected PanchangamDates with source version and freshness. | Importer validation/preview tests pass. |
| FR-035 | PANCHANGAM_AMAVASYA series generate occurrences from verified IsAmavasya source rows. | Amavasya generation fixture passes. |
| FR-036 | PANCHANGAM_NAKSHATRA series generate occurrences by normalized nakshatra matching. | Nakshatra generation fixture passes. |
| FR-037 | PANCHANGAM_TITHI series generate occurrences by exact masa+paksha+tithi matching. | Tithi generation fixture passes. |
| FR-038 | Recurrence generation uses a rolling horizon defaulting to 365 days, is idempotent, and never invents dates beyond source coverage. | Horizon/idempotency tests pass. |
| FR-039 | One-off edits to generated occurrences can be marked overrides and survive regeneration. | Override regression test passes. |
| FR-040 | Material EventSeries rule changes produce reconciliation preview before any destructive future-occurrence change. | Reconciliation-required test passes. |
| FR-041 | Every active recurring series has explainable Series Health and surfaces missing generation/source coverage problems. | Health fixtures pass and Command Center surfaces warning/error. |
| FR-042 | UI exposes Last Sync and relevant Last Calculated/Last Generated freshness for derived operational data. | Freshness UX test passes. |
| FR-043 | Initial rollout supports dry-run/previewed import of current clients, active collaborators, 30–90 day pipeline, and key recurring series; incomplete imports are reviewable. | Migration dry-run/apply tests pass. |
| FR-044 | Primary mobile navigation is Home/Today/This Week/Clients/More; Today/This Week use Compact Field Mode; lead Home is dashboard-first and assistant Home is assigned-ceremony-first. | Navigation/role UX E2E passes. |
| FR-045 | Compact ceremony rows have one primary action and no more than two secondary actions, while detail view exposes the full state model and limited communication hub. | Row-action contract/accessibility tests pass. |
| FR-046 | Assistant client search/list is limited to clients currently authorized by assigned-event visibility rules. | Unauthorized client search fixture returns no data. |

## Business rules

- Google Calendar is never the source of truth.
- A Form response is never a Client/Event/Task until promoted.
- Assistants cannot edit event-level internal/admin notes.
- `InternalNotes` are admin-only.
- Phone normalization occurs server-side.
- Event occurrence generation never overwrites an independently overridden occurrence.
- Panchangam source rows are curated reference data; no astronomical inference.
- Operational conflict warnings never masquerade as HTTP/version conflicts.
- A non-ready event always exposes at least one reason code.
- Suggested actions never silently change authoritative records.
- OutreachLog records launch only.
- A material confirmed-event date/time/location/type change requires client follow-up by default.
- Completed historical generated occurrences are not rewritten because a future Panchangam source version changed.

## App vs Form

| Action | Main app | Google Form |
|---|:---:|:---:|
| Create authoritative client | Yes | No |
| Create authoritative event | Yes | No |
| Submit request | Optional admin | Yes |
| Update own assignment | Yes | No |
| Submit correction request | Yes | Yes |
| Review/promote intake | Admin only | No |
| View schedule | Yes | No |

## Deferred

- arbitrary configurable client fields
- full EventTemplate/workflow engine
- reusable rich checklists
- numeric readiness percentage
- rich communication/delivery history
- route optimization/live travel-time API
- automatic conflict resolution
- generalized astronomical Panchangam engine
- generalized lunar recurrence beyond three supported source-driven modes
- advanced analytics
- payments/invoices/payouts
- WhatsApp Business API
