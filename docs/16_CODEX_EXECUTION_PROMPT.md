# Codex Execution Prompt

Paste the following at repository root:

---

You are implementing **Vadhiyar Calendar / Purohit Coordination Hub**.

This directory is the **complete authoritative v1.2 handoff**. Do not look for earlier v1.0/v1.1 packs.

Before changing code:
1. read `README.md`;
2. read every numbered file under `docs/` in order;
3. inspect all `contracts/`;
4. inspect `ux/vadhiyar_calendar_mobile_mock_v2.html` as design reference;
5. treat `source/legacy_prd/` as historical context only.

Your first task is **audit before implementation**.

Report:
- repository state: Implemented / Partially implemented / Missing / Conflicting / External setup unknown for frontend, backend, auth, authorization, Sheets repository/schema, cache, delta sync, outbox, Calendar, recurrence, Panchangam, readiness, operational risks, tasks, Forms intake, migration, UX, tests and deployment;
- actual coverage of FR-001 through FR-046 from `docs/18_REQUIREMENTS_CATALOG.md`;
- drift among enums/OpenAPI/requirements/sheet schema, backend models/services, frontend types, scripts and tests;
- smallest safe next implementation phase according to `docs/13_IMPLEMENTATION_PLAN.md`;
- exact lint/type/unit/integration/build/E2E validation commands.

Hard constraints:
- React + TypeScript + Vite on GitHub Pages;
- Python 3.12 + FastAPI on Cloud Run;
- Sheets accessed only by backend service identity;
- Calendar projection only;
- no AppSheet main app;
- no Apps Script primary API;
- no user Sheets/Drive/Calendar scopes;
- no frontend secrets;
- preserve IndexedDB cache-first reads, cursor deltas, outbox, idempotency, versions, audit and role projections;
- no datastore substitution without approved ADR.

Domain invariants:
- lifecycle/client-confirmation/coverage/readiness/tasks/operational-risks are separate;
- every non-ready event has reason codes/explanation;
- operational risk is not VERSION_CONFLICT;
- suggestions never silently mutate authoritative state;
- OutreachLog means launch, not delivery;
- Panchangam is curated source data: no astronomy calculation or invented dates;
- recurrence retries are idempotent;
- occurrence overrides survive regeneration;
- destructive rule/source reconciliation requires preview/explicit approval.

UX invariants:
`Home | Today | This Week | Clients | More`; lead Home is Command Center; assistant Home is assigned-first; Today/Week use Compact Field Mode; each row has one primary action and at most two secondary actions; attention states explain why; visual direction calm professional blue and accessible.

Do not start with broad redesign or UI polish. Audit actual code, then work phase-by-phase with tests and synchronized contracts/docs. Never claim an integration works without reproducible test/smoke evidence.

---
