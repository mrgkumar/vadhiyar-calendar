# ADR: Google Sheets mutation concurrency gate

## Status

Accepted for the v1.2 MVP boundary. Live mutation approval remains pending
external verification.

## Context

Google Sheets `batchUpdate` does not provide a conditional compare-and-swap
for an arbitrary row version. The backend can preflight the authoritative row
and enforce application-level `Version` checks, but an editor outside the
backend could still change a row between that read and the batch write.

The application must not present this as a fully transactional guarantee.

## Decision

The Google runtime remains fail-closed unless
`GOOGLE_MUTATIONS_ENABLED=true` is explicitly configured. That flag is an
operational approval, not a mock or proof of integration.

It may be enabled only after all of these conditions are verified:

- Cloud Run has one instance, one application worker, and request concurrency
  of one;
- operational worksheets and mutation ranges are protected from unsupported
  direct edits;
- the service identity can read and write the dedicated operational workbook;
- credentialed Sheets smoke tests and version/idempotency tests pass;
- backup, rollback, and dataset-generation procedures are ready.

The backend remains the only supported mutation path. Unsupported direct Sheet
edits are detected as schema/version/data drift and must go through review or
rollback; they are not silently merged.

The transactional adapter serializes mutations within its process and
re-reads the workbook immediately before composing `batchUpdate`. If that
re-read differs from the preflight snapshot, it raises a workbook-drift error
and submits no write. This is a fail-closed guard, not a distributed
compare-and-swap: the Cloud Run one-instance/one-worker/concurrency-one limits
remain required.

## Consequences

- A production deployment with the flag absent or false reports an unavailable
  configuration error instead of risking unapproved writes.
- Local and test modes continue to use the credential-free repository.
- Enabling the flag does not claim Google integration is proven; the Phase 0B
  smoke commands remain the evidence gate.
- A future higher-concurrency design requires a new ADR and a real conditional
  transaction strategy before relaxing the Cloud Run serialization limits.
