# ADR: Browser-only pilot authorization

Status: accepted for the pilot

## Decision

The pilot runs as a static browser application hosted by GitHub Pages. Google
Identity Services supplies the user identity, Google Drive supplies private
file storage and named-account ACLs, and Google Picker is required before the
application reads a shared projection or request file. The browser is not a
trusted authorization server, so the pilot uses one active admin device as the
sole authoritative writer.

The admin master remains encrypted with an admin-held workspace key. Each
assistant receives an authenticated encrypted projection containing only the
records and fields needed for that assistant. Assignment requests are
encrypted to an admin RSA-OAEP public key and placed in a per-assistant request
file. The admin private key is encrypted with the workspace key and remains on
the admin device. Digital signatures are deferred from the pilot.

## Drive ACL model

- Master: admin account only.
- Assistant projection: named assistant reader, admin writer.
- Assistant requests: named assistant writer, admin reader/writer.
- Both shared files must be selected with Google Picker before direct Drive API
  access under the narrow `drive.file` scope.

## Authorization limits

Projection contents and UI actions are least-privilege controls, not a
tamper-proof substitute for a trusted backend. Every admin approval still
checks workspace, assistant membership, assignment version, request type, and
request ID. Replays are idempotent. Revocation blocks new reads when Drive
permission and projection metadata are refreshed, but previously cached
plaintext cannot be remotely erased.

The browser validates a canonical pilot access context before accepting a
projection: `workspaceId`, `assistantId`, `recipient`, `authorizationVersion`,
`datasetGeneration`, and `expiresAt` must match the authorized session. The
request channel also carries non-secret workspace and assistant binding
metadata. These are consistency checks, not cryptographic proof of request
authorship.

## Consequences

This keeps the pilot credential-free on GitHub Pages and avoids a permanent
backend. It limits authoritative writes to one admin device and defers
multi-admin concurrency, signatures, operational Sheets synchronization, and
remote deletion guarantees to a later architecture decision.
