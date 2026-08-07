# System Architecture

## Logical architecture

```mermaid
flowchart LR
    B[Browser/PWA] -->|Google credential| AX[Auth Exchange]
    B -->|Session cookie + CSRF| API[Cloud Run FastAPI]
    API --> ACL[Authorization]
    API --> REPO[Sheets Repository]
    API --> DOM[Domain / Readiness / Risks]
    API --> SYNC[Sync Service]
    API --> REC[Recurrence / Panchangam]
    API --> CAL[Calendar Service]
    API --> INT[Intake Importer]
    REPO --> GS[(Google Sheets)]
    CAL --> GC[Google Calendar]
    B <--> IDB[(IndexedDB)]
    B <--> CS[(Cache Storage)]
```

Production should use `app.<domain>` for GitHub Pages and `api.<domain>` for Cloud Run under the same registrable domain so a same-site secure cookie is reliable.

Frontend stack: React, TypeScript, Vite, React Router, Dexie, Zod, optional TanStack Query for request orchestration only, service worker/Workbox, Vitest/Testing Library, Playwright.

Backend stack: Python 3.12, FastAPI, Pydantic v2, Google API libraries, audited Google ID-token validation, structured logging, pytest, Secret Manager.

Suggested backend modules: `auth`, `authorization`, `clients`, `colleagues`, `events`, `assignments`, `tasks`, `readiness`, `conflicts`, `recurrence`, `panchangam`, `sync`, `calendar`, `intake`, `outreach`, `sheets_repository`, `audit`, `health`.

## MVP write serialization

Cloud Run maximum instances = 1, request concurrency = 1, one application worker. This deliberately serializes spreadsheet mutations and protects global change sequencing/multi-sheet business writes. Relax only after transactional assumptions are redesigned.

## Repository rule

Batch reads/writes; avoid per-row network calls. Domain logic must not know worksheet coordinates outside the Sheets repository so a future database replacement is possible.
