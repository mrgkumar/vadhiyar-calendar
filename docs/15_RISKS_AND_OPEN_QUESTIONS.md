# Risks and Open Questions

## Non-blocking configuration decisions

- Initial EventType list/default durations/requirements.
- Panchangam source owner, exact workbook/worksheet, canonical vocabulary and source-version convention.
- Conflict-rule defaults: time buffer, lead-overlap policy, coverage requirements by event type.
- Full address visibility before assistant confirmation.
- Completed-event/archive/log retention.
- Final WhatsApp/email templates/languages.
- Whether external Calendar edits should later be detected for manual reconcile.

## Risks and mitigations

### Google Sheets transactional limits
Serialized writes, idempotency/versioning, batch repository and future repository migration boundary.

### API quota
IndexedDB local-first, cursor deltas, batching, bounded cadence, backend stable-config cache and load tests.

### Same-site auth deployment
Prove real custom-subdomain cookie behavior in Phase 0.

### Cached sensitive data
Account/dataset partition, least-privilege assistant payload, REVOKE, logout/account-switch rules.

### Derived-state drift
All authoritative writes through domain service, recalculation hooks, consistency checker and freshness timestamps.

### False-positive operational warnings
Configurable rules, reason text, acknowledge/dismiss, pilot tuning, no auto-reschedule.

### Panchangam source quality
Version/verification, preview, validation, backup, no astronomical guessing, no historical rewrite, Series Health.

### Mobile information overload
One dominant list badge, top reason inline, full state only in detail.

### Outreach misunderstanding
Use "launched" semantics; never claim delivered/reached without explicit evidence.

### Direct Sheet drift
Protection plus validator/reconciliation; raw untracked edits unsupported.

### Future scale
MVP serialization caps throughput intentionally; preserve repository/domain boundary for later datastore migration.
