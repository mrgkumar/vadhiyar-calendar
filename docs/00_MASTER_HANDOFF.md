# Master Handoff

## Product

**Product:** Vadhiyar Calendar  
**Engineering name:** Purohit Coordination Hub

A mobile-first shared operational system for a lead Hindu purohit and collaborating purohits to manage clients/families, ceremonies, assignments, confirmations, readiness, tasks, schedule/coverage risks, recurring observances, Calendar reminders, and quick communication actions.

The app complements WhatsApp and phone calls; it does not replace them.

## Architectural objective

Build a small-team app that is easy on Android phones, low-cost, secure without spreadsheet scopes for users, resilient to weak connectivity, conservative with Google API calls, and structured so the datastore can be migrated later.

## System boundary

```mermaid
flowchart TB
    subgraph Browser
      UI[React UI]
      IDB[(IndexedDB / Dexie)]
      SW[Service Worker / Cache Storage]
    end
    subgraph GoogleCloud
      API[FastAPI / Cloud Run]
      SM[Secret Manager]
      SA[Dedicated Service Account]
    end
    subgraph Workspace
      GS[(Operational Google Sheets)]
      GC[Google Calendar]
      PS[(Maintained Panchangam Sheet)]
    end
    UI <--> IDB
    SW --> UI
    UI -->|HTTPS JSON| API
    API --> SM
    API --> SA
    SA --> GS
    SA --> GC
    SA --> PS
```

## Sources of truth

| Concern | Source of truth |
|---|---|
| Clients/events/assignments/tasks | operational Google Sheets |
| Event lifecycle | `Events.LifecycleStatus` |
| Client confirmation | `Events.ClientConfirmationStatus` |
| Individual assignment response | `EventAssignments.AssignmentStatus` |
| Assistant coverage | backend-derived Event field |
| Readiness | backend-derived Event field + reasons |
| Operational schedule/coverage risks | `DetectedConflicts` |
| Recurrence intent | `EventSeries` |
| Panchangam recurrence reference | normalized `PanchangamDates` |
| Identity | verified Google `sub` |
| Application authorization | `Users` |
| Browser working view | IndexedDB reconciled from API |
| Offline pending mutations | browser outbox |
| Calendar reminders/display | Google Calendar projection |
| Outreach launch history | `OutreachLog` |
| Audit | `AuditLog` |
| Delta sync | `SyncChanges` |

## Core implementation principles

1. Local-first reads.
2. Server-authoritative writes.
3. Least-privilege role projections.
4. Explicit DELETE/REVOKE tombstones.
5. Idempotency for every mutation.
6. Optimistic concurrency with versions.
7. Calendar failure never loses an event.
8. No continuous polling.
9. No frontend private credentials.
10. No routine direct editing of protected data sheets.
11. Panchangam is imported reference data, not calculated astronomy.
12. Every attention state explains why.
13. Suggested actions do not mutate data until accepted.
14. `VERSION_CONFLICT` and operational schedule conflict are different concepts.

## Roles

### ADMIN
Lead purohit/delegated administrator with full operational management.

### ASSISTANT
Collaborating purohit linked to a colleague record; receives only authorized assigned-event context and can modify only permitted own fields.

### INTAKE SUBMITTER
No application role; may submit a restricted Google Form.

## Expected implementation

A monorepo with `frontend/`, `backend/`, `infra/`, `scripts/`, `tests/`, `docs/`, and `contracts/`, including Sheet bootstrap/validation, auth, local cache/delta/outbox, Calendar outbox, recurrence/Panchangam import, migration, mobile UX, tests, deployment and runbook.
