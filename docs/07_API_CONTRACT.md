# API Contract

The machine-readable baseline is `contracts/openapi.yaml`. Base path: `/api/v1`.

## Session/authentication

- `/auth/exchange` accepts a Google credential, verifies it, maps Google `sub` to an active `Users` row, and establishes a Secure HttpOnly application session.
- `/auth/me` returns current application identity/role.
- `/auth/logout` invalidates the session.
- State-changing requests require CSRF token and Origin validation.
- The OpenAPI contract declares the `vadhiyar_session` HttpOnly cookie and
  `X-CSRF-Token` header schemes. Ordinary users receive no Google API scopes;
  the browser only carries the application session.
- Session-cookie security is the OpenAPI default; liveness/readiness and
  credential exchange explicitly override it as public operations.

## Mutation protocol

All authoritative mutations require `Idempotency-Key`. Updates/deletes additionally require expected record version (for example `If-Match-Version`). Accepted mutations return canonical server records and create audit/sync evidence.

## Error vocabulary

```text
AUTH_REQUIRED
FORBIDDEN
VALIDATION_ERROR
VERSION_CONFLICT
IDEMPOTENCY_MISMATCH
CURSOR_RESET_REQUIRED
RECURRENCE_RECONCILIATION_REQUIRED
PANCHANGAM_SOURCE_INVALID
NOT_FOUND
RATE_LIMITED
```

Operational schedule/coverage warnings are domain records and are **not** HTTP/version conflicts.

## Bootstrap

`GET /bootstrap` returns an authorized initial dataset: bounded event summaries, related assignments, referenced client summaries, event types, relevant colleagues, open tasks, operational risk summaries, relevant series health, current cursor, schema version and dataset generation. Sensitive details hydrate separately/on demand.

## Client creation

`POST /clients` accepts a `{client, contacts}` envelope. The service requires a
non-empty `displayName` or `familyName`, `recordState`, and at least one usable
`PHONE` contact. Phone normalization and primary-contact uniqueness are
server-side rules; they are not delegated to a flat OpenAPI field requirement.

## Client contacts and important dates

Client contacts use nested `/clients/{clientId}/contacts` endpoints. Important
Gregorian annual dates use nested `/clients/{clientId}/important-dates`
endpoints. Their update and archive operations require `Idempotency-Key`,
`If-Match-Version`, CSRF, and admin authorization; archive creates a tombstone
rather than removing the source row. The owning client ID is carried through
the browser outbox so nested mutations cannot be redirected to another client.

## Delta

`GET /sync?cursor=<n>&limit=<n>` returns role-filtered `UPSERT`, `DELETE`, `REVOKE`, or `RESET` changes. Cursor older than `MinimumValidCursor` returns `CURSOR_RESET_REQUIRED`.

## Detail hydration

Summary records carry Version and, when useful, DetailVersion. Detail endpoints should support ETag/If-None-Match.

## Event writes

Create/update accepts the authoritative `coverageRequired` input and returns
the Event plus recalculated assistant coverage/readiness, visible affected
operational warnings, and projection/sync metadata. Material change behavior
is defined in the domain document. The derived coverage status itself is not
client-writable. Confirmation requests are rejected unless duration/end time,
location (or `locationPending`), Calendar projection choice, and coverage
requirement are present.

## Assignment writes

An assistant may modify only their own AssignmentStatus and AssistantNote. Server recalculates coverage, readiness and affected operational risks.

## Tasks

Target uses `relatedEntityType` + optional `relatedEntityId` with EVENT / CLIENT / ASSIGNMENT / INTAKE / NONE.

## Operational risks

Admin may list, recalculate, acknowledge, resolve and dismiss `DetectedConflicts`. Recalculation is idempotent by deterministic logical fingerprint.

## Outreach

`POST /outreach` records a WhatsApp/phone/email **launch**. It does not mean delivered, answered or contacted.

## Panchangam import

Admin-only preview/apply flow:
1. batch read maintained source;
2. map expected headers;
3. normalize canonical vocabulary;
4. validate dates/duplicates/ambiguity;
5. preview summary;
6. explicit apply;
7. update source version/freshness;
8. recalculate Series Health.

No browser-direct source access.

## Recurrence generation

## Panchangam candidate suggestions

`POST /panchangam/candidates` is an ADMIN-only, read-only query over verified
curated `PanchangamDates` rows. It accepts a ritual type, requested date range,
profile, and optional Tithi/Nakshatra/Amavasya conditions. Each result includes
reason codes, source provenance, source warnings, and a local daylight window.

An EventType may additionally declare `requiredClientProfileFields` inside its
structured Panchangam requirements. Event or series creation validates those
fields against the client's purpose-gated ritual profile before writing; the
supported vocabulary is limited to family tradition, gotra, pravara, Janma
Nakshatra, Janma Rashi, and previous annual observance date.

Results are explicitly `SUGGESTED` and require explicit acceptance before any
event or authoritative scheduling record is created. No browser-side astronomy
or silent mutation is performed.

`POST /panchangam/reconciliation-preview` provides a deterministic, read-only
source diff and fingerprint. The current Panchangam importer is append-only and
will not apply the reported updates or removals; any future destructive source
reconciliation must require explicit approval against this preview.

`POST /event-series/{id}/generate` generates only missing occurrences, preserves overrides, is retry-safe, and returns generation/Series Health summary. Material rule changes may return `409 RECURRENCE_RECONCILIATION_REQUIRED` with a keep/preserve/obsolete/create preview; destructive reconciliation requires explicit admin confirmation.

The explicit material-change flow is:

- `POST /event-series/{id}/reconciliation-preview` — read-only deterministic
  additions/removals/override-preservation preview;
- `POST /event-series/{id}/reconcile` — admin-only apply requiring the preview
  fingerprint, matching `If-Match-Version`, CSRF, idempotency, and
  `approved: true`.

Preview produces no authoritative, audit, or sync writes. Removed future
occurrences are tombstoned only during approved apply; overridden occurrences
remain preserved.

## Forms intake

Raw Form responses never directly create authoritative entities. Promotion is admin-only, validated, duplicate-aware, idempotent, audited and synchronization-aware. Import preview performs zero authoritative writes; repeated source-response IDs are reported as warnings and skipped. Review transitions are `NEW → IN_REVIEW → PROMOTED` or `NEW/IN_REVIEW → REJECTED`; promotion requires `IN_REVIEW`.

## Retry

Clients may auto-retry network, 429 and transient 5xx using bounded exponential backoff+jitter. Do not auto-retry auth, validation, idempotency mismatch, VERSION_CONFLICT, or recurrence reconciliation requirements.
