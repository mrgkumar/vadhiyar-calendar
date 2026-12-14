# Browser Pilot Threat Model

Status: active for the browser-only pilot.

## Trust boundaries

```text
Admin browser ── Google Identity ──> Drive ACL
     │                                  │
     ├─ Web Crypto: decrypt/approve     ├─ encrypted master
     ├─ IndexedDB: authorized cache      ├─ encrypted projection
     └─ review/publish                   └─ encrypted request channel

Assistant browser ── Picker + Drive ──> projection/request files
     │
     └─ Web Crypto: unlock projection and queue requests offline
```

Encrypted files are transport, not an authorization server. Drive ACLs limit
file access; the application validates workspace, assistant, recipient,
authorization version, dataset generation, expiry, ownership, and request ID
before using decrypted data.

| Component | May do | Must not be trusted to do alone |
| --- | --- | --- |
| Admin browser | approve pilot mutations and publish projections | prove a writable request author's identity |
| Assistant browser | read its projection and create requests | read the master or approve mutations |
| Encrypted master | carry authoritative pilot data | enforce access without keys and checks |
| Projection | carry least-privilege data | erase data already downloaded |
| Request channel | carry encrypted requests | authenticate a sender by encryption alone |
| Drive/Picker | limit transport access | replace application authorization |
| IndexedDB/offline state | cache and queue mutations | provide immediate remote revocation |

## Canonical invariants

- `workspaceId` is stable across master, projection, and request records.
- `assistantId` and `recipient` identify the intended owner.
- `authorizationVersion` invalidates old projections after access changes.
- `datasetGeneration` prevents mixing snapshots.
- `expiresAt` is checked before a projection is used.
- `requestId` is durable and idempotent.
- Assignment ownership, expected version, and request type are rechecked before approval.

## Explicit limitations

Encryption does not prove which assistant wrote a request through a writable
shared channel. The pilot therefore uses a named assistant/workspace binding
and one admin authoritative writer; concurrent appenders are not assumed safe.

Online revocation blocks new reads after permissions and metadata refresh. It
cannot erase plaintext, screenshots, browser storage, or an offline device
that already unlocked a projection. Expiry, key rotation, and reissue reduce
exposure but do not change that limitation.

## Acceptance implications

Live evidence must prove ACL denial, identity/workspace rejection, replay
idempotency, expiry/revocation messaging, and the difference between online
denial and residual offline data. It must not claim backend-grade authorization
or remote-deletion guarantees.
