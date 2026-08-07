# Legacy PRD → v1.2 Reconciliation

This file explains historical decisions; preceding docs/contracts are normative.

- **AppSheet required** → superseded by custom GitHub Pages PWA + Cloud Run API.
- **Pending Confirmation / Changed as lifecycle** → resolved: lifecycle remains INQUIRY/TENTATIVE/CONFIRMED/COMPLETED/CANCELLED; confirmation is separate; material change causes recalculation/follow-up effects.
- **Accepted / Declined assignment** → CONFIRMED / UNAVAILABLE; NEEDS_CLARIFICATION added.
- **Readiness score** → accepted concept, simplified to explainable categories; numeric percentage deferred.
- **Smart Daily Brief / Admin Insights** → accepted as operational Command Center, not broad BI.
- **Conflict detection** → accepted as configurable explainable warning engine; live routing/automatic resolution deferred.
- **Suggested actions** → accepted only as non-authoritative recommendations.
- **Last outreach** → accepted through append-only action-launch log, not delivery history.
- **Custom client fields** → deferred due to generic metadata/value/permission/search complexity.
- **Event templates/checklists** → EventType defaults only in MVP; full engine deferred.
- **Panchangam recurrence** → accepted as source-driven MVP with no astronomy, preview/validation, idempotency, overrides, reconciliation and Series Health.
- **Initial migration** → accepted with dry run/review/apply/verify.
- **Sync/calculation freshness** → accepted.
- **Pilot** → 2–3 users and observational refinement retained.
