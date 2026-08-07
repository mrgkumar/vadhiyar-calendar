# Product Scope

## MVP

- Clients: CRUD/search/archive, multiple contacts, primary contact, address/map, language/channel, notes/family context, important Gregorian dates, history, last outreach-launch summary.
- Colleagues: CRUD/search/archive, role/seniority/area/notes, contacts, optional User link.
- Ceremonies: one-time and generated recurring events, time/timezone/duration/location, requirements/notes, independent lifecycle/client-confirmation/derived-coverage/derived-readiness, provenance, Calendar state.
- Assignments: multiple collaborators, roles, individual responses, own assistant note.
- Tasks: EVENT/CLIENT/ASSIGNMENT/INTAKE/NONE target, due time, assignee, `IsBlocking`, status including `WAITING`; no workflow engine.
- Operational risk detection: assignment overlap, lead overlap, time-buffer risk, coverage gap; explainable, reviewable, no automatic rescheduling.
- Lead Command Center: Smart Daily Brief, Needs Attention, Next Up, tasks, confirmations, risks, Series Health, sync/Calendar failures, Admin Insights and Review Queue.
- Assistant Home: assigned ceremonies first.
- Today/This Week: cache-first Compact Field Mode with filters and explicit attention reasons.
- Communication: WhatsApp/call/email/map/copy/share/follow-up; launch telemetry only for WhatsApp/call/email.
- Recurrence: Gregorian monthly/annual/custom interval plus Panchangam Amavasya/Nakshatra/masa+paksha+tithi using maintained reference data.
- Recurrence safety: 365-day default horizon, idempotent generation, occurrence overrides, reconciliation preview, Series Health.
- Calendar: confirmed-event projection through outbox; failures do not roll back core data.
- Google Forms: quarantined intake, explicit admin promotion/rejection.
- Reliability: IndexedDB cache-first, cursor deltas, offline reads/outbox, versions, idempotency, audit, freshness.
- Migration: dry-run/preview/apply/verify for current clients, active purohits, 30–90 day pipeline and key recurring series.

## Deferred

Arbitrary custom fields; full event-template/workflow engine; reusable rich ritual checklists; numeric readiness percentage; rich communication history; live route optimization; automatic conflict resolution; astronomical/general lunar engine beyond supported modes; attachments; advanced BI; payments/invoices/payouts; WhatsApp Business API; public client portal.

## Non-goals

Do not replace WhatsApp, become accounting software, make Calendar the operational database, expose Sheets to browser, grant assistants broad spreadsheet access, or design MVP for hundreds of concurrent users.
