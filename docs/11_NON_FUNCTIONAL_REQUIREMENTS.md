# Non-Functional Requirements

## Mobile usability
Usable from 320 CSS px upward; comfortable touch targets; no routine horizontal tables; status not color-only; critical field actions should be thumb-friendly where practical.

## Perceived performance
Cached Home/Today/This Week render from IndexedDB without waiting for API. Network reconciliation happens after local render. Avoid full dataset reloads and N+1 detail calls.

## Connectivity resilience
Offline reads after bootstrap; pending mutations survive reload; reconnect flushes outbox then delta; Calendar/Google API outage cannot lose core data.

## Data integrity
UUIDs, versions, idempotency, audit/change evidence, deterministic occurrence keys, override preservation, migration preview before writes.

## Privacy/security
HTTPS; no frontend secrets; no ordinary user data-service scopes; server authorization; account-partitioned cache; explicit REVOKE; minimum assistant disclosure; no third-party tracking by default.

## Google API efficiency
Batch Sheets calls, bounded sync cadence, no per-row network loops, backend caching of stable configuration where safe, Calendar outbox, backoff/jitter, quota/load tests.

## Scalability
MVP is small-team. Domain/repository boundaries must make a later database migration feasible.

## Maintainability
Typed models, explicit service/repository layers, pinned lockfiles, lint/format/typecheck, tests, runbooks, machine-readable contracts, ADR for architecture deviations.

## Accessibility
Semantic controls, keyboard support, visible focus, readable type, sufficient contrast, icon/text status plus color.

## Observability
Structured logs: request ID, action/path, actor/entity IDs where appropriate, duration, external API status and error code. Avoid full sensitive note/raw payload logging.

## Recovery
Workbook backup/restore, dataset-generation cache reset, Calendar rebuild from authoritative Events, versioned Panchangam import and migration rollback procedure.

## Freshness
UI exposes Last Sync, pending local changes, derived-state calculation time, series generated/calculated time and Panchangam source version/coverage as relevant.

## Cost
Prefer GitHub Pages + bounded Cloud Run + efficient Google API usage; no unnecessary managed DB in MVP.
