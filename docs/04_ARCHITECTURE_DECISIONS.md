# Architecture Decisions

1. **Custom PWA, not AppSheet.** React/TypeScript/Vite on GitHub Pages.
2. **Cloud Run API is mandatory.** Browser never talks directly to Sheets/Calendar.
3. **Google Sheets is MVP datastore.** Business logic stays in typed backend services, not formulas/macros.
4. **Google Calendar is projection only.** Failures queue/retry and never lose events.
5. **Google Identity Services is identity only.** Users do not receive Sheets/Drive/Calendar scopes.
6. **Production app session uses Secure HttpOnly cookie** on same-site custom subdomains plus CSRF/origin protection; no long-lived bearer token in localStorage.
7. **IndexedDB/Dexie is durable local data.** Query caches are not the database.
8. **Cursor-based delta synchronization.** Routine opens do not redownload everything.
9. **Offline mutation outbox.** Optimistic local changes are reconciled with canonical server response.
10. **Server-authoritative idempotent writes.** Every mutation has RequestID/idempotency and version checks where applicable.
11. **MVP writes are serialized** because Sheets lacks needed transactional guarantees.
12. **Operational sheets are protected.** Raw direct edits that bypass version/change/audit are unsupported data drift.
13. **Google Forms are quarantine.** Raw response → IntakeRequest → explicit admin promotion.
14. **Panchangam recurrence is source-driven.** No astronomical calculation/invention.
15. **Lifecycle, client confirmation, coverage, readiness, assignments, tasks and operational risks are independent.**
16. **Operational conflict ≠ VERSION_CONFLICT.** One is business risk, one is concurrency error.
17. **Explainability before numeric scoring.** Readiness categories + reasons; numeric score deferred.
18. **Outreach log is launch telemetry only.** No delivery/contact inference.
19. **Suggested next actions are non-authoritative** until user accepts an action.
20. **This v1.2-complete pack is the sole handoff baseline.** No earlier version pack is required.
