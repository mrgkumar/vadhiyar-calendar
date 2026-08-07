# Local Cache and Delta Synchronization

## Goal

Normal screen rendering must not wait for Google Sheets/network.

```mermaid
flowchart LR
    OPEN[Open screen] --> READ[Read IndexedDB]
    READ --> SHOW[Render immediately]
    SHOW --> CHECK{Sync due?}
    CHECK -->|No| END[Done]
    CHECK -->|Yes| DELTA[Fetch delta]
    DELTA --> APPLY[Atomic local apply]
    APPLY --> SHOW
```

## Storage

Cache Storage: application shell, JS/CSS, icons and offline fallback.

IndexedDB: authorized records/details, cursor, configuration, risk/series summaries, pending mutations and failed diagnostics.

Suggested Dexie stores: `users`, `clients`, `clientDetails`, `colleagues`, `events`, `eventDetails`, `eventSeries`, `assignments`, `tasks`, `eventTypes`, `detectedConflicts`, `pendingMutations`, `syncState`.

## Cache identity

Database name includes `environment + GoogleSubject + DatasetGeneration`. Never reuse another account's cache.

## Bootstrap

Default new-device/reset bootstrap includes events today-30d through today+180d, related assignments, referenced clients, event types, relevant colleagues, open tasks, visible operational warnings, relevant series/health and cursor/schema/dataset generation. Hydrate older/sensitive details on demand.

## Delta

`GET /api/v1/sync?cursor=1847&limit=200`

Operations: UPSERT / DELETE / REVOKE / RESET.

`REVOKE` means authorization was withdrawn and local record/detail must be removed.

## Atomic cursor application

1. Fetch page.
2. Open one IndexedDB transaction.
3. Apply upserts.
4. Apply DELETE/REVOKE.
5. Update cursor.
6. Commit.

Never advance cursor if local application fails.

## Cursor reset

Backend maintains MinimumValidCursor. Old cursor or incompatible DatasetGeneration returns CURSOR_RESET_REQUIRED; frontend reboots authorized dataset after preserving safe pending diagnostics.

## Detail hydration

Summary Version/DetailVersion determines whether cached detail can be reused. Support ETag/If-None-Match.

## Intelligent sync defaults

| Trigger | Action |
|---|---|
| app open, last sync <30s | use cache, skip immediate request |
| 30s–2m | render then sync |
| >2m | render then start delta immediately |
| foreground after >60s | delta sync |
| pull/manual refresh | forced delta |
| background tab | no polling |
| active screen | at most one routine delta check / 2 min |
| connection restored | flush outbox, then delta |

Pilot evidence may tune these values.

## Mutation outbox

Each pending mutation stores RequestID, entity type/id, operation, base version, payload, created time, retry count and last error.

Optimistic local state may be shown for simple safe fields. Complex recurrence reconciliation should await authoritative server result rather than fabricate derived local state.

Auto-retry only network/429/500/502/503/504 with truncated exponential backoff+jitter. Never auto-retry auth/validation/version/reconciliation errors.

## Multi-tab

Use BroadcastChannel to announce canonical changes and reduce duplicate outbox flushing. Idempotency remains correctness protection if coordination fails.

## Storage persistence/offline UX

Request persistent storage where supported but recover from eviction via bootstrap. Offline screens show LastSyncAt, pending count and review-needed failures while allowing cached navigation.

## Logout/account switch

Stop sync/retries, close current Dexie DB, clear sensitive in-memory state and never send another account's pending requests.

## Direct Sheet edits

Protected operational sheets are primary defense. Any emergency direct-edit safety mechanism must create version/sync/audit evidence; untracked raw edits are unsupported and detected by validation/reconciliation.
