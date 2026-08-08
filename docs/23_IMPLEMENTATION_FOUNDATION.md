# Implementation Foundation — Phase 0A / Phase 1

This document records the greenfield foundation delivered after the handoff audit.

Operational startup, validation, and external smoke procedures are maintained
in `docs/24_OPERATIONS_RUNBOOK.md`.

`CHECKSUMS.sha256` remains the immutable checksum snapshot for the original
handoff package. It is not a CI gate after implementation files and normative
contract closure changes are added.

## Phase 0A complete locally

- repository structure and CI scaffolding;
- contract and sheet-schema validation without Google credentials;
- typed backend enum/row models and an in-memory Sheets repository seam;
- Gregorian client important dates use the canonical `GREGORIAN_ANNUAL` mode
  across the contract, backend, cache, and sheet verifier;
- active-ID, foreign-key, JSON, enum, boolean, and uniqueness verification;
- enum verification is worksheet/column-specific, so values from a different
  contract enum cannot silently pass validation;
- contract validation checks uniqueness and list shape for every canonical enum
  vocabulary, including values used only by Sheets or frontend projections;
- duplicate checks target each worksheet's primary ID rather than foreign-key
  columns, and validation covers configured foreign keys plus polymorphic task
  targets;
- workbook verification also reports active uniqueness violations for Google
  subjects, contact phone keys, primary contacts, assignment/queue keys,
  intake/idempotency keys, sync sequence keys, and system-state keys;
- credential-free, checksum-bound workbook backup and zero-write restore
  preview tooling is available for migration rehearsal;
- FastAPI liveness/readiness surface;
- mounted local FastAPI health-route smoke coverage through a local Uvicorn
  process, including required security headers, the `no-store` cache policy,
  a credentialed mutation CORS preflight, and a protected event-route
  `AUTH_REQUIRED` response without a session; its local origins and unavailable
  runtime mode are pinned so ambient production environment variables cannot
  alter the proof or silently enable an in-memory fallback;
- mobile controls expose keyboard-visible focus treatment and the browser shell
  has a regression check for it;
- frontend route shell;
- Dexie schema and account/dataset-partitioned database identity;
- fictional IndexedDB fixture rendering proof.
- cached ceremony detail exposes the authoritative last operational-calculation freshness timestamp;
- the frontend sync mapper preserves the complete machine-readable readiness
  reason list (`code` plus `explanation`) in the event cache while retaining a
  first-reason display fallback;
- backend contract loading resolves both repository checkouts and the Cloud Run
  image layout, where the application and shared contracts are copied to
  separate `/app` subpaths;
- contract validation compares the normalized OpenAPI method/path surface with
  the mounted FastAPI application, so undocumented or missing backend routes
  fail the local and CI contract gate;
- that route check pins a credential-free local runtime during import, so
  ambient production variables cannot make contract validation require Google
  credentials;

## Phase 0B not yet verified

These require external setup and are intentionally not mocked as proven:

```text
python scripts/smoke_google_identity.py
python scripts/smoke_google_sheets.py
python scripts/smoke_google_calendar.py
```

The Sheets and Calendar scripts are non-invasive by default. Their `--live`
paths use ADC and dedicated test resources, write only a marker, verify the
result, and clean up where applicable. The GIS live check validates session
cookie flags without printing the credential, and Calendar cleanup failures
are surfaced explicitly. They remain `NOT YET VERIFIED` until the real service
identity, workbook, and Calendar are configured.
- The Sheets live smoke refuses to write when its dedicated test workbook ID
  matches a configured operational workbook ID.

Required setup: Google OAuth client ID, Cloud Run service, Secret Manager session secret, dedicated service account, test operational workbook, test Calendar, app/api custom subdomains, GitHub Pages repository settings, and GitHub Actions secrets.

## Phase 3 local foundation

- Google identity verification is a fail-closed interface; the default runtime
  verifier rejects credentials until the real Google verifier is configured.
- Active application users are resolved by verified Google `sub` through a
  directory interface.
- Sessions use signed Secure/HttpOnly cookies, revocable server-side session
  records, bounded lifetime, and a separate CSRF token.
- Each authenticated request revalidates the user’s active authorization,
  role, colleague assignment, and authorization version against the directory;
  drift or lookup failure revokes the session instead of trusting stale claims.
- ADMIN and ASSISTANT projections are tested separately; assistant payloads
  exclude internal notes, unrelated clients/events, and intake payloads.
- Assistant event detail limits nested assignments to the assistant’s own
  colleague assignment while retaining event-level derived coverage/readiness.
- Event detail operational-risk reads include both primary and related-event
  conflict links, matching the cache projection and operational-risk model.

## Phase 4 core domain foundation

- client creation validates name, usable phone, contact normalization, and
  primary-contact uniqueness;
- assignment mutations enforce the assistant/admin write boundary at the
  domain-service layer as well as the HTTP schema: assistants may update only
  status and assistant note, while administrators may also update assigned
  role; ownership and event-link fields are never writable;
- assistant event-detail and sync projections now minimize nested assignment,
  task, and operational-conflict records by removing audit and conflict-rule
  metadata while retaining the operational fields needed in Compact Field Mode;
- lifecycle, client confirmation, coverage, readiness, tasks, and operational
  risks remain independent domain inputs;
- coverage and readiness are derived with machine-readable reasons and human
  explanations;
- material confirmed-event changes increment version, request client follow-up,
  and retain Calendar projection intent without sending communication;
- confirmed event creation, confirmation transitions, and material confirmed-event edits invoke the deterministic conflict recalculation seam with a derived idempotency key; UI display remains non-mutating;
- Event and assignment mutation responses reread the authoritative event after
  conflict recalculation, so returned readiness reasons and versions cannot
  lag a derived operational-risk update.
- explicit `CoverageRequired` is persisted on Events and recurring-series
  defaults; coverage is no longer inferred from assignment-row presence;
- confirmation boundaries reject missing duration/end time or missing location
  decisions instead of allowing an invalid confirmed state to be repaired only
  by readiness calculation;
- a credential-free core service enforces client existence, assignment
  uniqueness, and optimistic version checks.

## Phase 5 local cache foundation

- bootstrap writes authorized projections and cursor atomically;
- delta UPSERT/DELETE/REVOKE changes apply in one IndexedDB transaction;
- cursor advancement rolls back with failed writes;
- UPSERT, DELETE, and REVOKE changes with an older record version cannot
  overwrite or remove a newer cached record, while their page cursor still
  advances;
- dataset-generation changes and RESET pages require bootstrap;
- API bootstrap/delta mapping preserves event operational-calculation freshness
  through the authorized cache and ceremony detail surface;
- pending mutations are preserved during bootstrap;
- assistant delta authorization loads the current event/assignment graph once
  per page rather than issuing a worksheet read for every changed record;
- `SyncClient` uses a transport interface and does not perform network work
  while rendering a screen.

## Phase 6 local mutation foundation

- pending mutations persist RequestID/idempotency key, base version, payload,
  retry count, next attempt, and review error;
- duplicate RequestIDs are idempotent only when the request body matches;
- safe optimistic writes are optional and remain pending until canonical server
  data is applied;
- network/429/5xx failures use bounded exponential backoff; auth, validation,
  version, and reconciliation failures require review;
- accepted canonical responses reconcile through the delta path;
- mutation reconciliation applies every canonical change fetched through the
  target cursor, including related event/conflict/readiness changes, before
  advancing the local cursor;
- BroadcastChannel coordination is available without making it a correctness
  dependency.
- The outbox channel is partitioned by the authenticated cache database name;
  enqueue, retry, and flush operations signal sibling tabs, which reread
  IndexedDB rather than trusting the message payload as state.

## Phase 7A local Calendar foundation

- confirmed, non-deleted events with projection enabled are queued;
- Calendar work is coalesced per event and uses CREATE/UPDATE/DELETE operations;
- transient provider failures move to RETRY with bounded delay;
- permanent failures move to FAILED and remain visible;
- provider failure never removes or rolls back the authoritative event;
- Calendar remains an outward projection and is hidden behind a provider
  interface until real service-account setup exists.

## Phase 7B local operational-risk foundation

- conflict rules are typed, configurable, and loaded by conflict type rather
  than hard-coded thresholds;
- assignment overlap, lead overlap, time-buffer, and coverage-gap warnings
  are materialized with deterministic fingerprints, reason codes, explanations,
  suggested actions, and rule/version provenance;
- assignment create/update mutations invoke the same conflict recalculation seam after their atomic assignment/event coverage transaction;
- repeated recalculation updates one logical warning instead of duplicating it;
- acknowledged, resolved, and dismissed warning state is retained, while an
  open warning that disappears from the input is resolved;
- operational-record version errors use a domain `ConflictVersionError` and are
  kept distinct from HTTP `VERSION_CONFLICT` terminology;
- the engine is credential-free and persistence-agnostic; EventService now
  invokes it for confirmed-event creation and material changes, while live
  Google Sheets transaction execution remains the external setup seam.

## Phase 7C local recurrence foundation

- Gregorian `NONE`, monthly-day, annual-date, and custom-interval rules are
  generated without external services;
- Panchangam Amavasya, Nakshatra, and Tithi matching consumes only verified,
  active curated source rows and never calculates or invents dates;
- generation uses `<series-id>|<local-date>` keys, carries series-version
  provenance, and preserves overridden occurrences;
- effective horizons and source coverage produce `HEALTHY`, `WARNING`, or
  `ERROR` Series Health results;
- import/reconciliation persistence and destructive preview/approval flows are
  intentionally still outside this credential-free seam.

## Repository transaction foundation

- `TransactionalInMemorySheetsRepository` is the credential-free executable
  seam for the future Google Sheets adapter;
- CREATE/UPDATE/DELETE/REVOKE mutations require stable IDs and expected row
  versions where applicable;
- accepted mutations atomically produce the authoritative row, `AuditLog`,
  `SyncChanges`, and `ProcessedRequests` evidence;
- duplicate RequestIDs replay the original result only when the mutation body is
  identical; changed bodies fail closed;
- deletes remain tombstones and emit the corresponding delta operation;
- worksheet coordinates remain behind the repository and all rows are checked
  against the exact schema.

## Google Sheets repository adapter

- `GoogleSheetsRepository` reads exact worksheet headers and rows through the
  Google Sheets values API and validates every row against `sheet_schema.yaml`;
- Values API cells are normalized at the repository boundary: `*JSON` columns
  become decoded objects and canonical boolean columns become Python booleans,
  keeping credentialed reads consistent with the in-memory repository;
- `list_typed_rows()` exposes the canonical Pydantic row-mapper seam for typed
  operational reads; worksheet/dict reads remain available for domain services
  that intentionally operate on the repository transaction model;
- Core typed rows use the contract-backed enum classes for record state,
  occurrence source, task target, and task status, so invalid values fail at
  the repository boundary;
- The row-mapper registry now covers all 21 authoritative worksheets: domain
  rows use typed Pydantic models, while audit/idempotency/sync bookkeeping rows
  use an explicit permissive envelope for their JSON payload columns;
- workbook verification checks the complete expected worksheet set;
- append writes preserve schema column order and serialize JSON/boolean cells
  explicitly;
- Google client creation is injected, so local tests use a fake transport and
  no credentialed request is represented as proven;
- the adapter is backend-only and is not imported by frontend code.
- Live workbook verification now applies the shared cross-row gate as well as
  headers: enum values, active IDs, and configured foreign-key references are
  rejected before the adapter reports the workbook usable. Export verification
  remains available through `scripts/verify_sheets.py` for the broader report.
- The same gate rejects configured active composite duplicates, including
  occurrence keys, assignment pairs, source-response keys, Calendar queue
  keys, contact normalization keys, primary-contact duplicates, and
  authorization/idempotency keys.
- Direct Google append operations and transactional Google preflights run this
  workbook gate before submitting a Sheets write, so schema-valid row shape
  alone cannot create a duplicate authoritative key.
- The credential-free `verify_sheets.py` command invokes the same canonical gate;
  its additional diagnostics are limited to CLI-specific malformed-cell and
  polymorphic-task checks.
- `verify_consistency.py` explicitly uses a lightweight row-shape mode for
  focused derived-state fixtures; it is not a replacement for strict workbook
  verification.

The schema bootstrap utility now has an explicit ADC-backed `--apply` path that
creates only missing worksheets and initializes blank headers after checking
existing header drift and refusing non-empty headerless worksheets. Its live execution remains `NOT YET VERIFIED` until a
dedicated operational workbook and service identity are configured.

The same explicit apply seeds only missing `SystemState` markers, stable
fictional-safe EventTypes, and configurable ConflictRules. Existing rows are
never overwritten; repeated bootstrap runs are idempotent.
Credential-free bootstrap plans contain the same defaults, using a stable
fixture dataset generation marker for reproducible local verification.

Cloud Run now has a manual GitHub Actions deployment workflow using OIDC/WIF,
Secret Manager injection for the session secret, repository-root source build,
and the required max-instance/concurrency limits. Live deployment remains
`NOT YET VERIFIED` until the documented project variables and secrets exist.
The Cloud Run workflow runs local contract/backend/frontend gates before deploy
and probes `/api/v1/health/live` afterward; the Pages workflow likewise gates
the frontend artifact before upload.

## Credentialed Sheets composition

- `build_sheets_service()` uses Cloud Run/Application Default Credentials with
  the Sheets scope only; it does not accept browser tokens or add Drive scope;
- Google SDKs are optional (`pip install -e 'backend[google]'`) and are lazily
  imported so local foundation tests remain credential-free;
- live smoke setup is: enable Sheets API, grant the Cloud Run service identity
  editor access to a dedicated test workbook, set
  `SMOKE_TEST_SPREADSHEET_ID`, then run:

```bash
pip install -e 'backend[google]'
python scripts/smoke_google_sheets.py --live
```

- until those steps exist, `python scripts/smoke_google_sheets.py` reports
  `NOT YET VERIFIED` and performs no write.

## Google identity verifier

- `GoogleIdentityVerifier` verifies a GIS credential server-side with Google’s
  ID-token verifier and the configured OAuth client ID;
- required `sub`, email, display-name, and `email_verified` claims are enforced;
- provider failures become authentication failures and never create a session;
- the default application auth dependency remains fail-closed until a real
  Users repository is composed, so local identity tests do not imply live GIS
  integration.

## Sheets-backed authorization directory

- `SheetsUserDirectory` resolves active authorization by Google `sub` from the
  protected `Users` worksheet;
- inactive/deleted users, malformed rows, and unknown roles fail closed;
- role, colleague linkage, and authorization version are carried into the
  application session model;
- the default local auth dependency still uses an unavailable verifier and an
  empty in-memory directory until the credentialed repository is composed.

## First authoritative CRUD slice: client creation

- client creation uses the normative `{client, contacts}` contract;
- domain validation requires display or family name plus at least one usable
  phone contact, with normalized phone values and primary-contact checks;
- client and contact rows are written through one local batch transaction with
  audit, processed-request, and delta evidence;
- retrying the same idempotency key replays stable aggregate IDs without
  duplicating rows;
- `/api/v1/clients` POST is admin-only, CSRF-protected, and fail-closed until a
  credentialed client repository service is injected; full client CRUD remains
  a subsequent slice.

## Client read slice

- `ClientReadService` lists and hydrates client details from named repository
  records, including contacts and important dates;
- ADMIN receives authorized client records, while ASSISTANT records are limited
  to clients connected to the assistant’s assigned events;
- `/api/v1/clients` GET and `/api/v1/clients/{clientId}` GET use the authenticated
  session and return `503` until the authoritative read service is composed;
- unknown or unauthorized detail records return `404` rather than leaking
  existence.

## Client update/archive slice

- PATCH accepts only authoritative client fields and merges against the current
  row before exact-schema validation;
- PATCH and archive require `If-Match-Version`, `Idempotency-Key`, CSRF, and an
  ADMIN session;
- stale writes return `VERSION_CONFLICT`, while changed idempotency bodies are
  separate mutation conflicts;
- DELETE is implemented as an archive tombstone and emits a DELETE delta;
- retrying an accepted patch or archive replays without duplicating audit or
  sync evidence.

## Client contact slice

- nested contact list/create/update/archive endpoints are implemented behind
  client authorization checks;
- PHONE contacts are normalized server-side, duplicate active phone values are
  rejected, and only one active primary contact is permitted per client;
- contact mutations use the same admin/CSRF/idempotency/expected-version rules
  and produce audit and sync evidence;
- contact archive is a tombstone, and unauthorized client/contact access is
  represented as `404`.

## Client important-date slice

- nested list/create endpoints support the MVP Gregorian annual model;
- month/day combinations are validated against the calendar, including leap
  day handling, before any write;
- no lunar calculation, Panchangam inference, or date invention is performed;
- creation uses stable idempotency IDs and emits standard audit/sync evidence;
- unauthorized client access returns `404`, and the unconfigured repository
  boundary remains fail-closed.

## Colleague and colleague-contact slice

- colleague list/detail/create/update endpoints are implemented with named
  schema fields and optimistic versions;
- ADMIN receives full colleague records, while ASSISTANT projections omit
  internal colleague notes;
- direct colleague and colleague-contact reads match the cache/sync
  projection: assistants can access only their linked colleague record and
  contacts, while admins retain the full colleague catalog;
- colleague contacts support authorized list/create operations with server-side
  phone normalization and duplicate/primary checks;
- colleague and colleague-contact mutation services independently enforce
  administrator authorization, so direct service callers cannot bypass the
  API route guard;
- colleague mutations use idempotency, audit, and sync evidence and fail closed
  until an authoritative repository service is composed.

## Event-type slice

- event types support authorized list and ADMIN create/update operations;
- duration, preparation note, requirements, record state, and sort order map to
  the exact `EventTypes` worksheet columns;
- mutations use stable idempotency IDs, optimistic versions, audit records, and
  sync deltas;
- this catalog seam precedes ceremony CRUD and does not embed workflow or
  checklist behavior.

## Users authorization-control slice

- UserAccessService create/update operations independently enforce
  administrator authorization in addition to the API route guard;
- ADMIN-only Users list/create/update routes map to the exact protected Users
  worksheet fields;
- active Google subjects are unique among non-deleted authorization rows;
- changes to role, active state, colleague linkage, or Google subject increment
  `AuthorizationVersion`;
- mutation retries replay without duplicating evidence, and authorization
  conflicts remain distinct from record-version conflicts;
- the runtime identity/session dependency remains fail-closed until this
  service is composed with the credentialed Sheets repository.

## Ceremony create/read slice

- event create/list/detail routes map authoritative event fields to the exact
  `Events` worksheet schema;
- create validates client and optional event-type references and records manual
  occurrence provenance;
- coverage and readiness are derived server-side, with machine-readable reason
  codes and explanations persisted for every non-ready state;
- assistant event reads are assignment-scoped and omit internal notes;
- assignment mutation, event PATCH/archive, recurrence generation, and Calendar
  projection remain separate subsequent slices.

## Ceremony update/archive slice

- event PATCH accepts only authoritative input fields; derived coverage,
  readiness, reason JSON, and operational-calculation timestamps are server-owned;
- material changes on confirmed events increment the version, set client
  confirmation to `NEEDS_FOLLOW_UP`, recalculate readiness, and preserve
  Calendar projection intent;
- event create/update/archive is ADMIN-only at both API and service boundaries;
  assistant event access remains read-only apart from own-assignment responses;
- stale writes produce `VERSION_CONFLICT`, while archive emits a tombstone and
  the contract’s `204` response;
- assignments, operational-conflict materialization, and actual Calendar API
  writes remain independent follow-on integrations.

## Authorized sync projection foundation

- bootstrap and delta payload construction is separated from worksheet access;
- ADMIN receives authorized operational rows, while ASSISTANT receives only
  assigned events and minimum related client/task/assignment data;
- assistant deltas retain tasks assigned to the user or related to an assigned
  event; unrelated task changes become explicit revocations rather than being
  silently exposed;
- internal event notes are excluded from assistant payloads;
- DELETE/REVOKE changes remain explicit sync records, including when a cached
  assistant record is no longer authorized;
- change-feed reads sort by authoritative `ChangeSeq` at the repository
  boundary, so delta pagination does not depend on physical worksheet row order;
- dataset generation and cursor are included in bootstrap metadata; generation
  is read from the authoritative `SystemState` marker when present, with the
  `fixture-1` fallback limited to credential-free local tests; network API
  wiring remains behind the authenticated service boundary.

## Sync API boundary

- `/api/v1/bootstrap` and `/api/v1/sync` are registered with authenticated
  route handlers and typed responses;
- the default dependency returns `503 SYNC_UNAVAILABLE` until the credentialed
  Google Sheets repository is injected;
- local route tests call the handlers with an in-memory repository; the
  framework-level Starlette/httpx clients remain unsuitable in this runtime.
  The credential-free `scripts/smoke_local_api.py` Uvicorn process smoke
  exercises the actual HTTP middleware, health endpoints, and unauthenticated
  protected-route boundary instead.

## Frontend sync transport

- `HttpSyncTransport` calls the authenticated `/api/v1/bootstrap` and
  `/api/v1/sync` endpoints with credentials included;
- Zod validates response envelopes before data enters Dexie;
- backend worksheet names and fields are mapped into canonical frontend sync
  entities, including event readiness explanations;
- HTTP failures remain errors and cannot advance the local cursor;
- no API origin, OAuth secret, or Google credential is bundled as a frontend
  default.

## Client creation contract

Client creation uses `{client, contacts}`. The backend implementation must enforce a non-empty display or family name and at least one usable `PHONE` contact; this cross-resource rule is not reduced to a flat OpenAPI field requirement.

## Assignment foundation

- `AssignmentService` and `/api/v1/assignments` provide authorized assignment listing, ADMIN-only creation, and ADMIN/own-assistant status/note updates.
- Active event/colleague assignment uniqueness is enforced server-side.
- Assignment mutations use idempotency keys and optimistic assignment versions.
- Assignment create/update and the affected event's derived coverage/readiness fields are applied as one local transaction. Coverage remains derived from active assignments; it is not client-writable.
- The service uses the existing repository batch seam. The credentialed Google Sheets implementation still requires a production transaction adapter before live mutation integration.

## Task foundation

- `TaskService` and `/api/v1/tasks` support ADMIN creation, authorized listing, optimistic update, and archive tombstones.
- Task creation independently enforces ADMIN authorization at the service
  boundary; assistants are limited to progress updates on authorized tasks.
- Task detail reads use the same authorized projection as listing, so the cached `/tasks/:taskId` surface has a server-side detail seam without exposing unrelated assistant tasks.
- Tasks support the contract's `EVENT`, `CLIENT`, `ASSIGNMENT`, `INTAKE`, and standalone `NONE` targets; linked targets must exist before creation/update.
- EVENT-linked task create/update/archive mutations recalculate the owning event's server-derived coverage/readiness fields in the same repository batch, including blocking overdue-task reasons.
- `WAITING` plus `WaitingOn` remains lightweight task state and does not introduce a workflow/dependency engine.
- ASSISTANT users see tasks assigned to their application user or linked to their assigned events, and may update only their own progress fields.

## Operational conflict foundation

- `ConflictService` wires the deterministic risk engine to `ConflictRules` and `DetectedConflicts` without treating operational warnings as version conflicts.
- Public conflict recalculation and status mutation enforce ADMIN
  authorization; derived recalculation triggered by an already-authorized
  assignment/event mutation uses a separate internal service seam so assistant
  assignment responses remain functional without exposing conflict mutation.
- Recalculation materializes logical fingerprints into versioned sheet records, deduplicates repeated findings, closes missing findings through the engine, and uses deterministic child request IDs for retry idempotency.
- `/api/v1/conflicts` provides role-filtered reads, ADMIN recalculation, and ADMIN status acknowledgement/resolution updates.
- Live recalculation still depends on a credentialed transactional Sheets adapter; the in-memory repository proves the domain/persistence behavior only.

## Intake foundation

- `IntakeService` and `/api/v1/intake-requests` provide ADMIN-only list/detail/import/review operations.
- IntakeService independently enforces administrator authorization for those
  operations, so direct callers cannot bypass the API route guard.
- Import has an explicit `apply` flag: preview validates and normalizes rows with zero authoritative writes; apply writes only quarantined `IntakeRequests` rows.
- Intake rows retain the raw payload and remain separate from Clients/Events until an explicit promotion.
- `NEW_CLIENT` and `NEW_EVENT` promotions call the existing validated domain services and persist promoted references; unsupported `UPDATE_REQUEST` promotion returns a validation error.
- Import and review mutations retain idempotency, optimistic versions, audit rows, and sync deltas through the transactional repository seam.

## Communication launch foundation

- `OutreachService` and `/api/v1/outreach` support WhatsApp, phone, and email launch logging for authorized event/client/assignment targets.
- `OutreachLog` records the launch actor, channel, target, context, and timestamp only; it does not claim delivery, answered calls, or successful contact.
- Outreach launch authorization rejects archived event, client, and assignment targets before writing an `OutreachLog` row.
- Launch retries replay the original record idempotently. The repository now correctly supports the contract's non-versioned append-only `OutreachLog` worksheet.

## Source-driven recurrence foundation

- `SeriesService` exposes curated Panchangam preview/import, EventSeries creation, occurrence generation, and Series Health reads.
- recurrence mutation methods independently enforce administrator
  authorization in addition to the API route guard;
- Panchangam dates are accepted only as supplied Gregorian source rows with source label/version; no astronomical calculation or invented date is performed.
- Generation supports the existing Gregorian and source-driven recurrence modes, writes independent Events with `SERIES_GENERATED` provenance, avoids duplicate occurrence keys, and preserves occurrence overrides.
- Generation retries use deterministic child request IDs. A source-coverage warning is retained when the curated source ends before the requested rolling horizon.
- Generated local occurrence times are interpreted in the configured backend default timezone before UTC persistence; the event retains that timezone for later display/projection.
- Generation uses the caller-supplied clock for the rolling-horizon calculation, persists the effective horizon for freshness, and treats that persisted value as an output marker rather than a stale cap on the next run.
- Rule/default changes now have a read-only deterministic reconciliation preview and an explicit fingerprint/version approval endpoint; preview writes no authoritative data, non-overridden removed occurrences become tombstones, and overrides are retained.
- Configured deployments expose the same flow to admins from the cached Series Health surface; preview is a direct read, while approval enters the existing IndexedDB outbox and waits for the canonical EventSeries delta.
- Client cache/detail now carries the existing authoritative address, map, preferred-language/contact-channel, postal-code, and notes fields; admin edits queue the same versioned Clients mutation, while assistants remain read-only.
- Admin client creation accepts those same optional profile fields inside the normative `{client, contacts}` envelope; the required name/usable-phone validation remains unchanged.
- Client detail now renders authorized ceremony history and resolves linked Gregorian important dates to the cached EventSeries title; assistants receive history from assigned-event projections but no series-management options.
- Ceremony detail now provides Copy and Share browser actions plus an admin-only explicit Create Follow-up action that queues a lightweight EVENT task; communication wording still records launch/copy/share actions without claiming delivery or contact success.
- API responses now apply baseline security headers (CSP, frame/content/referrer/permissions policies, and HSTS); the static frontend shell carries a matching CSP allowing only same-origin application code plus explicitly required GIS/API/Map origins.
- Backend request logs are structured JSON with request ID, method, path, status, and duration; credentials, cookies, request bodies, and authorization headers are intentionally excluded.
- The live Google Sheets source import and transactional production adapter remain external setup seams; local tests use the exact in-memory schema.
- EventSeries list and health API reads are ADMIN-only, matching the least-privilege projection rule; assistants receive only assigned event data through bootstrap/delta.

## Calendar projection queue foundation

- Calendar queue enqueue/retry mutations enforce ADMIN authorization at the
  service boundary; Calendar remains an outward projection and never becomes
  the operational source of truth.
- `CalendarQueueService` and `/api/v1/calendar/queue` expose ADMIN queue inspection and optimistic retry scheduling.
- Queue records are derived outward projection work; Calendar is never read as operational truth and no browser/user Calendar credential is introduced.
- The existing pure provider adapter remains responsible for actual create/update/delete processing and is not claimed as live integration until dedicated Calendar setup exists.
- Google Calendar projections explicitly carry `reminders.useDefault=true`; reminder timing remains configured on the dedicated Calendar rather than becoming authoritative application data.
- Confirmed event creation and material updates now enqueue Calendar projection work in the same local transactional mutation batch; archive queues deletion when a projected Calendar event exists.

## Credentialed Sheets transaction seam

- `GoogleSheetsTransactionalRepository` preflights mutations through the same transactional in-memory model used by local tests, then emits one Google Sheets `batchUpdate` containing changed entity rows and audit/sync/idempotency evidence.
- Existing worksheet coordinates remain behind the adapter; rows are written in authoritative schema order and optimistic versions are checked before the network mutation is sent.
- Loaded workbook snapshots initialize the transactional change-sequence counter
  from the existing `SyncChanges` maximum, preserving global cursor monotonicity
  across Cloud Run requests and process composition.
- The adapter now exposes the same `list_changes`, `get_row`, and `get_processed` read seam used by synchronization and domain services; these reads remain backend-only and schema-validated.
- Google Sheets `batchUpdate` is atomic for the submitted request. The adapter serializes in-process mutations and re-reads the workbook immediately before writing, failing closed with workbook drift if the authoritative snapshot changed. This narrows the race window but is not a distributed compare-and-swap; production mutation composition remains disabled until the ADR's external concurrency strategy is explicitly verified.
- Detected workbook drift is translated at the API boundary to a structured retryable `503 AUTHORITATIVE_WORKBOOK_DRIFT`; it is not reported as an operational warning or a row `VERSION_CONFLICT`.
- The adapter is credential-free to import and tested with an injected fake Google service. It is not reported as live-proven until service identity/workbook setup exists.

## Local service composition

- API service dependencies share one credential-free transactional repository when `VADHIYAR_RUNTIME_MODE=local` (or `test`), allowing local domain routes to use the same state and evidence stores.
- `compose_google_repository` provides an explicit ADC/injected-service composition seam for Sheets integration tests and later Cloud Run wiring; it is not selected implicitly by runtime mode.
- The default runtime mode is unavailable/fail-closed; production does not silently fall back to the in-memory store. Authentication remains fail-closed until a real identity verifier and user directory are composed.
- `ENVIRONMENT=production` refuses local/test runtime modes, so a misconfigured Cloud Run service cannot serve non-authoritative in-memory data.
- Google runtime composition is additionally gated by explicit
  `GOOGLE_MUTATIONS_ENABLED=true` approval because Sheets batch updates do not
  provide arbitrary-row compare-and-swap; the concurrency decision is recorded
  in `docs/25_ADR_GOOGLE_SHEETS_CONCURRENCY.md`.
- `/api/v1/health/ready` is a cheap local/configuration check: local/test mode reports deferred external dependencies, while production reports them as unavailable and returns HTTP 503 until an authoritative repository is composed. It never performs a Google API call on each probe.

## Legacy migration foundation

- `LegacyMigrationService` and `scripts/migrate_legacy.py` implement a conservative preview/apply/verify seam for JSON exports.
- Preview performs zero repository writes. Apply requires `--apply`, writes valid client/colleague records through domain services, and quarantines incomplete client rows as reviewable `IntakeRequests`.
- Missing phone numbers, names, dates, or other required values produce explicit warnings; the migration never fabricates authoritative values.
- The current utility is credential-free and operates on an injected repository; production Sheets apply remains pending external setup.

## Cache-first UX foundation

- The React shell now renders Home, Today, This Week, Clients, and More from IndexedDB-backed fixture records without a blocking network request.
- Today filters the authorized cached events by each event's local timezone date
  and renders every matching ceremony; it does not truncate the day to one row.
- This Week filters the same cache to the current Monday–Sunday window in each
  event's local timezone while retaining Compact Field Mode and offline-first
  rendering.
- Event rows retain the authoritative `ClientID` relationship while the shell
  resolves the visible family label from the authorized cached Clients
  projection; a missing client record leaves the server-provided fallback
  unchanged.
- Lead Home shows Command Center sections and explainable attention reasons; assistant Home is assigned-ceremony-first.
- Today/This Week use Compact Field Mode rows with one primary action and two secondary communication/map actions.
- Assistant client views use the authorized fixture projection; no broader client list is exposed by the local UI seam.
- Authenticated bootstrap and delta payloads now include `ClientContacts`
  for authorized clients, preserving phone/email/WhatsApp communication
  actions after the workspace leaves local fixtures; assistant contact rows
  remain assignment-scoped.
- When an assistant loses the last assignment for an event, delta reconciliation
  emits explicit revocations for the event and its dependent client, contacts,
  important dates, related tasks, and operational risks. Shared-client access
  and directly assigned tasks are preserved when still independently authorized.
- Event and client archival deltas also withdraw dependent assistant-visible
  client details when the prior assignment graph proves that the records were
  authorized, without disclosing unrelated contact IDs.

## Background delta reconciliation

- `reconcileInBackground` runs after IndexedDB data is rendered and uses the existing cursor/delta transport when `VITE_API_ORIGIN` is configured.
- Missing API configuration skips network work; transient/offline failures leave cached records and cursor unchanged.
- Cursor or dataset reset uses an atomic authorized bootstrap; transient
  bootstrap failures leave the prior cache untouched. No routine screen open
  performs a blocking full reload.
- A dataset-generation reset now returns `RESET_REQUIRED` unless the
  authenticated workspace supplies the replacement-cache seam; authenticated
  reset handling closes the old partition, bootstraps the new generation, and
  rebinds the active workspace before further mutations.
- Authenticated workspaces continue reconciliation after initial load on a
  60-second interval and on online/visible transitions; lifecycle listeners
  are removed when the session or cache closes, and overlapping runs are
  serialized.

## Browser mutation transport

- `HttpMutationTransport` sends the existing REST mutation endpoints with
  `Idempotency-Key`, `If-Match-Version`, credentials, and the browser-readable
  CSRF token.
- It does not treat a domain mutation response as cached truth. After a
  successful mutation it reads the current local cursor, consumes authorized
  deltas, and returns the matching canonical change to the outbox.
- Server-generated IDs on CREATE are taken from the endpoint result before
  delta reconciliation. Missing IDs, missing canonical deltas, unsupported
  entities, CSRF failures, validation errors, and version conflicts fail
  explicitly.

## Outbox lifecycle and review state

- `flushOutboxInBackground` runs after the cached screen and normal delta
  reconciliation; missing API configuration skips network work entirely.
- The shell reads durable outbox counts from IndexedDB and shows pending,
  scheduled-retry, and needs-review states under More.
- A reviewed mutation can be explicitly moved back to `PENDING` with the Retry
  action; this does not mutate authoritative data or claim that the retry
  succeeded.

## Browser validation

- `frontend/playwright.config.ts` starts the Vite shell and runs browser scenarios for primary navigation, cached Command Center rendering, assistant assigned-first Home, Compact Field Mode actions, and assistant client authorization filtering.
- The configured Chromium E2E suite has been executed successfully; it does not exercise credentialed Google integrations.

## Authentication boundary validation

- Production authentication remains fail-closed until a real Google identity verifier and protected Users-sheet directory are composed; no development token mode is enabled by default.
- The route/dependency seam is covered with fictional identities: exchange produces an HttpOnly session cookie plus a readable CSRF cookie, session resolution is cookie-based, logout requires same-origin plus the matching CSRF token, and revoked sessions cannot authenticate.
- `require_admin_session` rejects valid ASSISTANT sessions, and `SheetsUserDirectory` ignores inactive, deleted, or malformed authorization rows rather than granting access.
- `current_session` receives typed settings through FastAPI dependency injection, keeping configuration testable and avoiding hidden global settings reads.
- `compose_google_auth_service` provides the explicit `AUTH_MODE=google` composition: server-side Google ID-token verification plus the protected Google Sheets `Users` directory. The default `AUTH_MODE=unavailable` path rejects all credentials, including fictional development tokens.
- `frontend/src/api/auth.ts` provides a typed browser seam for credential exchange, current-session lookup, and CSRF-cookie-backed logout. Requests include browser credentials; the frontend never verifies Google tokens or stores Google secrets.
- `/auth/me` now returns the authenticated Google subject as part of the typed principal. `resolveSession` uses fixture mode only when no API origin exists; configured API deployments remain loading/authenticated/auth-required/error states and never render fictional data for an unauthenticated browser.

## Authenticated cache bootstrap

- `bootstrapAuthenticatedCache` fetches the authorized bootstrap through the
  API, learns the server dataset generation, and applies records to the
  correctly partitioned IndexedDB identity.
- The provisional bootstrap database transfers pending outbox records before
  it is removed; a failed bootstrap does not leave a final cache behind.
- The last successful dataset generation is tracked only as a local cache hint;
  when a new authenticated bootstrap arrives, pending outbox records from that
  prior generation are transferred before the old cache is retired. If local
  storage is unavailable, bootstrap remains correct and simply loses this
  best-effort cross-generation hint.
- After bootstrap, normal delta reconciliation and outbox flushing reuse the
  same authenticated database. Browser code never accesses Sheets directly.

## Cache-backed client read slice

- Authorized `Clients` and `ClientContacts` rows are mapped into typed cache
  records with normalized IDs, contact flags, and version fields.
- The Clients route now opens a detail view from IndexedDB, showing record
  state, version, locality, and cached contact information without a network
  read on navigation.
- Fictional assistant fixtures contain only the authorized client/contact
  projection; an absent client renders an explicit not-found state.

## Client mutation UX slice

- ADMIN client detail supports a small display-name/locality edit form; the
  edit uses the cached record version and enqueues an idempotent `UPDATE`.
- Optimistic writes merge the patch into the existing cached record rather
  than replacing unrelated fields. The UI says “saved locally” until the
  authoritative delta is accepted.
- ASSISTANT client detail remains read-only, and no client mutation is sent
  without an ADMIN role projection.

## Ceremony mutation UX slice

- Today/This Week rows open a cache-backed ceremony detail view with the
  independent lifecycle, client-confirmation, assistant-coverage, and
  readiness dimensions visible together.
- ADMIN can edit only authoritative event fields currently supported by the
  MVP form: title, lifecycle, and client confirmation. Coverage, readiness,
  and readiness reasons remain derived/read-only.
- Ceremony edits use the cached event version and outbox idempotency; the UI
  reports local queue acceptance and preserves the derived state until a
  canonical delta arrives.

## Assignment and coverage UX slice

- `EventAssignments` rows are mapped into typed IndexedDB records with event,
  colleague, role, assignment status, note, and version fields. Derived
  coverage/readiness fields are intentionally absent from the assignment
  record.
- Ceremony detail displays assignment status independently from the event
  coverage and readiness badges. ADMIN users can update any authorized
  assignment; assistants can update only the assignment matching their
  colleague identity.
- Assignment changes use the cached assignment version and the existing
  idempotent outbox. The browser does not recompute coverage; the backend
  assignment service recalculates the affected event atomically and the next
  authorized delta replaces the cached derived state.

## Task visibility UX slice

- Authorized `Tasks` rows are mapped to typed cached records including target,
  blocking, status, and `waitingOn` context; assistants receive only their
  authorized fictional projection in local fixtures.
- The Command Center and More route now expose cached task attention without
  introducing dependencies, workflow orchestration, or a full task CRUD UI.
- More links to a cache-backed task detail route. Authorized users can queue
  only lightweight progress fields (`taskStatus`, `waitingOn`, and `note`),
  using the cached version; assistants are editable only when the task is
  assigned to their authenticated user.

## Communication launch UX slice

- Ceremony detail exposes only the supported communication actions for the
  cached primary contact: Call, WhatsApp when enabled, Email when available,
  and Map when a maps URL is present.
- Configured deployments record WhatsApp/phone/email launches through
  `POST /api/v1/outreach` with CSRF and idempotency headers. Fixture mode does
  not pretend to have written an authoritative OutreachLog.
- UI copy says “outreach launched” and explicitly avoids claims about message
  delivery, answered calls, or successful contact.

## Intake cache and review visibility slice

- Admin-authorized `IntakeRequests` rows now participate in bootstrap/delta
  projection and have a dedicated typed IndexedDB store. Assistants receive
  neither the rows nor the queue.
- More exposes the admin intake review queue and a cached request detail view.
  The detail explicitly remains quarantined: viewing it does not create a
  client or event.
- Review, reject, and promote are protected mutation operations; frontend
  controls require ADMIN authorization and explicit mapped-field promotion.
- Admin “Mark in review” and “Reject request” now enqueue the protected
  review endpoint as idempotent `intakeRequests` mutations with cached
  versions. The browser does not optimistically invent an intake status; it
  waits for the authoritative delta.
- Promotion is available only after mapped-field validation is presented in
  the UI, so a review action cannot silently create a client or event.
- The intake detail now provides explicit mapping forms for `NEW_CLIENT` and
  `NEW_EVENT`. Client promotion requires a display/family name plus a usable
  phone; event promotion requires an existing cached client, title, date, and
  time. `UPDATE_REQUEST` promotion now requires an existing mapped client and
  task title, then creates an explicit CLIENT-linked follow-up Task rather than
  silently mutating the client record.
- Valid mappings are sent as an explicit `PROMOTE` review mutation through the
  outbox. Missing values fail locally before any request is queued, and the
  authoritative promotion response remains responsible for creating records.
- The `UPDATE_REQUEST` detail form now maps an existing client, task title,
  note, and optional blocking flag into the explicit CLIENT-linked follow-up
  task workflow; it never patches the client directly. Fictional local fixtures
  cover this mapping path.

## Operational-risk cache visibility slice

- `DetectedConflicts` now participates in authorized bootstrap/delta
  projection. Admins receive all active operational warnings; assistants
  receive only warnings attached to their assigned events.
- More exposes severity, business conflict type, reason, and suggested action
  as operational risks. These records are separate from HTTP `409`
  `VERSION_CONFLICT` handling.

## Operational-risk status review slice

- Admins can queue `ACKNOWLEDGED`, `RESOLVED`, or `DISMISSED` status changes
  with the cached conflict version through `PATCH /conflicts/{id}`.
- The UI updates only the local risk projection optimistically; the backend
  remains authoritative and the next bootstrap/delta replaces the record.
- These actions never represent an operational warning as a
  `VERSION_CONFLICT`.

## Calendar projection queue cache slice

- Admin bootstrap/delta projections include `CalendarSyncQueue`; assistant
  projections exclude this operational admin queue.
- More exposes queue operation/status/error context from IndexedDB and lets an
  admin queue a versioned retry through `/calendar/queue/{id}/retry`.
- The browser never treats Calendar as authoritative; retry remains outward
  projection work and the canonical queue delta remains server-owned.

## Series Health projection slice

- Admin bootstrap/delta projections include active `EventSeries` health rows;
  assistant projections exclude the series-management surface.
- IndexedDB retains health status, machine-derived explanation text, and last
  calculated/generated timestamps.
- Command Center and More surface `WARNING`/`ERROR` series health with the
  explanation and both calculated/generated freshness timestamps, while
  recurrence generation and series-rule mutation remain backend domain
  operations.

## Admin client creation UX slice

- Admin Clients includes a small creation form; assistants do not receive the
  create surface.
- The form validates display/family name plus a 7–15 digit phone before it
  queues the normative `{client, contacts}` payload.
- Creation remains an outbox mutation with server-generated canonical IDs; the
  browser does not invent an authoritative client record before its delta.

## Admin one-time ceremony creation UX slice

- More includes a minimal admin-only one-time ceremony form using an existing
  cached client, local date/time, timezone `Asia/Kolkata`, optional location,
  and title.
- New ceremonies are queued as `TENTATIVE` with unknown client confirmation
  and Calendar projection disabled; no recurrence or Calendar business logic
  is introduced in this form.
- Invalid or incomplete input is rejected locally, and accepted input waits
  for the authoritative event delta rather than fabricating a permanent ID.

## Admin colleague/contact management cache slice

- Authorized sync projects colleague records and nested colleague contacts into
  Dexie; assistant projections are limited to the linked colleague and omit
  internal colleague notes.
- More exposes the admin colleague list, colleague creation, and nested phone
  contact creation forms.
- Colleague contact creation uses the protected nested endpoint through the
  outbox and preserves server-side normalization and primary-contact rules.

## Admin assignment creation UX slice

- Admin ceremony detail can queue an assignment for a cached colleague with an
  explicit assigned role and independent assignment status.
- Assignment creation uses the existing idempotent `/assignments` endpoint;
  the backend recalculates event coverage/readiness atomically and the browser
  waits for the authoritative event and assignment deltas.
- Assistants retain only their own assignment status/note editing surface and
  cannot create assignments.

## Admin event-type catalog slice

- event-type mutation services independently enforce administrator
  authorization in addition to the API route guard;
- Admin bootstrap/delta projections include active `EventTypes`; assistants do
  not receive the admin catalog projection.
- More lists cached event types and lets an admin queue a catalog creation with
  duration, requirements, record state, and sort order.
- One-time ceremony creation may select an existing cached event type. This is
  catalog linkage only; it does not introduce templates, checklists, or other
  deferred workflow behavior.

## Client important-date cache projection slice

- Authorized bootstrap/delta now carries the Gregorian `ClientImportantDates`
  worksheet into the browser cache.
- Admins receive dates for authorized clients; assistants receive dates only
  for clients attached to their assigned events.
- The cache preserves the curated Gregorian month/day model and linked series
  reference without adding lunar calculation or recurrence behavior.

## Curated Panchangam cache projection slice

- ADMIN bootstrap projections now include verified `PanchangamDates` rows in a
  versioned Dexie store; ASSISTANT bootstrap projections remain empty for this
  source data.
- The frontend transport maps Gregorian date, timezone, masa, paksha, tithi,
  nakshatra, Amavasya flag, source version, verification, and record state
  without calculating or inventing dates.
- The projection is source data only. Recurrence generation remains a backend
  domain operation and the browser cannot promote a Panchangam row into an
  occurrence by itself.
- The frontend now has a CSRF-protected, idempotent import transport for the
  ADMIN preview/apply endpoint. It sends explicit `apply=false` or
  `apply=true` intent and validates the result envelope; fixture mode does not
  expose an import control or claim an authoritative write.
- The authenticated ADMIN More/tools surface exposes the same preview/apply
  controls only when an API origin is configured; preview and apply feedback
  reports accepted, written, and warning counts without claiming astronomical
  calculation.
- Admin client detail can validate and queue a new Gregorian important date
  through the nested `/clients/{id}/important-dates` endpoint; assistants have
  read-only visibility and no mutation control.

## Admin client contact creation slice

- Client detail supports validated phone/email contact creation through the
  nested `/clients/{id}/contacts` endpoint.
- New contacts are queued through the idempotent outbox; primary-contact
  uniqueness and normalization remain authoritative service rules.
- Assistant client detail remains read-only and does not expose this form.

## Admin task creation slice

- More exposes a lightweight admin task form for standalone or typed linked
  tasks, the five authoritative statuses, blocking state, waiting context, and
  notes.
- Task creation is queued through the existing idempotent `/tasks` endpoint;
  no dependency or workflow engine is introduced.
- Assistants retain task progress/update behavior only where already
  authorized and do not receive the admin creation form.

## Client search and archive slice

- Clients provides cache-local text search across name and locality fields.
- Admins can queue a version-checked archive mutation; the cached row remains
  visible until the authoritative tombstone/delta arrives.
- Assistants receive neither archive controls nor an admin mutation surface.

## Admin colleague editing slice

- More exposes versioned editing for colleague role description, area, and
  record state alongside the existing colleague/contact management surface.
- Changes use the existing `/colleagues/{id}` patch endpoint and outbox; the
  server remains responsible for authorization and authoritative row version.
- Assistants continue to receive only their own minimized colleague projection.

## Admin event-type editing slice

- More exposes versioned editing for event-type name, duration, requirements,
  and record state.
- Catalog duration and sort-order values from Sheets are normalized from either
  numeric or string cell representations before entering IndexedDB.
- Event types remain a catalog/linkage model; templates and workflow behavior
  remain deferred.

## Client contact archival slice

- Admin client detail can queue version-checked contact archival through the
  nested `/clients/{id}/contacts/{contactId}` endpoint.
- The mutation transport preserves client scoping for nested contact DELETEs;
  the cached contact remains until the authoritative tombstone/delta arrives.
- Assistants have no contact archive control.

## Admin event archival slice

- Cached event detail exposes an admin-only, version-checked archive action.
- The action uses the existing event DELETE endpoint and outbox; the event
  remains visible until the authoritative tombstone/delta is applied.
- Assistants have no event archive control.

## Delta authorization regression fix

- Assistant event delta authorization now derives assigned colleague IDs from
  assignments for the changed event, matching bootstrap projection behavior.
- Regression coverage verifies assigned assistants receive minimized UPSERTs
  while unrelated assistants receive explicit REVOKEs.
- Assistant deltas now suppress tombstones and access-revocation markers for
  admin-only entities such as Users, EventTypes, EventSeries, Panchangam,
  intake, and Calendar queue records.
- Revocation emission is also ownership/assignment scoped for assignments,
  tasks, colleagues, contacts, important dates, and operational conflicts, so
  unrelated IDs are not disclosed while visible event/client access can still
  be withdrawn.

## Admin task archival slice

- Admin task detail can queue version-checked archival through the existing
  task DELETE endpoint.
- The cached task remains visible until the authoritative tombstone/delta is
  applied; assistant task editing remains limited to authorized assigned work.

## Admin authorization projection seam

- Authorized bootstrap now includes `Users` only for ADMIN sessions; assistant
  bootstrap remains explicitly empty for that worksheet.
- The browser cache has a versioned `users` Dexie store and canonical typed
  projection fields for role, colleague linkage, active state, and
  authorization version.
- User mutations route through the existing idempotent `/users` API seam; no
  assistant-facing user-management UI or data projection is introduced.
- Regression coverage verifies the least-privilege boundary and user record
  mapping.

## Admin authorization management slice

- More now exposes an ADMIN-only authorized-user panel with fictional-safe
  create and versioned role/colleague/active-state edits.
- Changes use the existing offline outbox and `/users` mutation contract;
  authoritative IDs and authorization versions still come from the server.
- The frontend role-switch regression test verifies the panel disappears for
  assistants, matching the fail-closed sync projection.

## Security configuration hardening

- Mutation CSRF dependencies now compare the supplied token to the active
  session token in addition to checking the configured application origin.
- Production settings fail closed unless Google authentication, HTTPS origins,
  and secure session cookies are explicitly configured.
- Contract CI scans frontend source to reject direct Google data-service URLs,
  service-account/private-key material, and client secrets; GIS identity is the
  only allowed browser-side Google integration.
- Session `SameSite` is typed/configurable with `lax` as the default; unsafe
  `SameSite=None` configuration is rejected unless secure cookies are enabled.
- The API now uses exact-origin credentialed CORS for the separately hosted
  GitHub Pages frontend, with only the headers required by sync, idempotent
  mutations, CSRF, and request tracing; wildcard origins are not allowed.
- Typed settings canonicalize origins without trailing slashes and reject
  paths, credentials, and non-HTTP(S) values so CORS and Origin validation use
  the browser's exact origin representation.
- API responses also send `Cache-Control: no-store`; IndexedDB remains the
  deliberate cache boundary for authorized operational data.
- The Calendar service identity uses the narrower `calendar.events` scope for
  projection operations; browser users still receive no Google scopes.
- Credential-free factory tests assert that Sheets and Calendar use separate
  ADC scope lists and contain no Drive, user-profile, or browser OAuth scope.
- Credential-free local/test settings now start without Google identifiers and
  use a backend-only development session secret; production rejects empty or
  `.env.example` placeholder identifiers and session secrets before startup.

## Phase 0B identity smoke harness

- `scripts/smoke_google_identity.py --live` now performs the real deployed
  `POST /auth/exchange` flow using configured API/frontend origins and a
  supplied `SMOKE_TEST_GOOGLE_ID_TOKEN`.
- It verifies user fields plus both session and CSRF cookies without printing
  the credential, and checks the credentialed CORS response for the frontend
  origin. Default execution remains `NOT YET VERIFIED`.

## Deployment seam hardening

- The Cloud Run image now installs `backend[google]`, so the credentialed
  Google client path is present in the production image.
- GitHub Pages deployment explicitly configures Pages before uploading the
  Vite artifact. Both live deployments remain external-setup dependent.

## Panchangam source consistency hardening

- Panchangam imports now deduplicate same-source retries and return the prior
  accepted result for the same idempotency key without rewriting timestamps.
- Recurrence matching collapses multiple verified source versions for one
  Gregorian date deterministically, preventing duplicate generated
  occurrences while preserving curated source data.
- Workbook verification now detects duplicate active
  `GregorianDate + Timezone + SourceVersion` keys.

## Calendar provider adapter seam

- Added a backend-only `GoogleCalendarProvider` implementing create/update/delete
  projection calls with the configured Calendar ID.
- External event IDs are deterministic from the authoritative Event UUID, so an
  ambiguous create retry converges instead of creating a second event.
- Google 429/5xx failures are retryable; permission/not-found and invalid event
  data are surfaced as non-retryable provider errors.
- The adapter is covered by fake-service tests; live Google Calendar access is
  still `NOT YET VERIFIED`.

## Intake review and promotion hardening

- Protected import preview remains zero-write and now reports duplicate source
  responses both within a batch and against previously quarantined requests.
- A new request with the same source response is skipped with a warning rather
  than producing a repository collision; retries using the same idempotency
  key replay the original accepted result.
- Review state transitions are enforced: `NEW` can enter `IN_REVIEW` or be
  rejected, and only `IN_REVIEW` can be promoted or rejected.
- Regression tests cover duplicate warnings, transition rejection, explicit
  promotion, audit/idempotency, and quarantine-before-promotion behavior.
- ADMIN More now provides a network-only protected manual import form with
  separate preview and explicit apply actions; it is hidden in fixture/offline
  mode and never reads Sheets from the browser.

## Legacy migration event and series coverage

- LegacyMigrationService requires an administrator for authoritative apply;
  preview remains credential-free and non-mutating.
- Migration preview validates and counts event and EventSeries records rather
  than only clients and colleagues.
- Apply now writes valid one-off events and recurring series through the same
  domain services used by the API, preserving derived state and audit/sync
  evidence.
- Invalid event or series records are quarantined as `IntakeRequests` for
  explicit review; they are never silently dropped or filled with fabricated
  values.
- Client migration detects normalized phone duplicates within the source and
  against existing contacts, reports them in preview, and quarantines them on
  apply instead of attempting an ambiguous authoritative create.
- The credential-free migration CLI remains a local preview/apply harness;
  authoritative Google Sheets apply and production verification remain
  external-setup work.
- `scripts/verify_migration.py` now combines the workbook schema/data verifier
  with migration-report count checks for a reproducible local verify step.

## Explicit Google runtime composition

- `VADHIYAR_RUNTIME_MODE=google` now composes the backend-only
  `GoogleSheetsTransactionalRepository` with Application Default Credentials.
- Local/test mode remains the only mode that selects the credential-free
  in-memory repository.
- Missing settings, optional Google dependencies, or ADC failures return an
  unavailable runtime and fail readiness/API dependencies closed; they never
  silently fall back to memory.
- This is a composition and failure-boundary proof only. Live Sheets access
  remains `NOT YET VERIFIED` until dedicated external infrastructure exists.

## Calendar projection worker seam

- `compose_google_calendar_processor` wires the authoritative Sheets runtime
  to the backend-only `GoogleCalendarProvider` and durable queue processor.
- `scripts/process_calendar_queue.py` provides an inert-by-default local
  command and an explicit `--live` path for Cloud Run/worker verification.
- The worker uses a deterministic system actor for audit evidence and never
  treats Calendar as operational source of truth.
- Live queue processing remains `NOT YET VERIFIED` until ADC, Sheets, and a
  dedicated Calendar are configured.

## Browser GIS sign-in seam

- The unauthenticated frontend now loads the official GIS client only when a
  public `VITE_GOOGLE_CLIENT_ID` is configured and renders its sign-in button.
- GIS returns an ID token to the browser callback, which immediately sends it
  to backend `POST /auth/exchange`; the browser does not verify or persist the
  token as an application session.
- The backend remains authoritative for token verification, active Users
  authorization, session cookies, and CSRF state.
- This browser path is locally type/lint/build tested but remains
  `NOT YET VERIFIED` until a real GIS client ID, deployed API, and active
  authorized user exist.
- Authenticated users now have a Sign out action that calls backend
  `/auth/logout`, clears in-memory authorized projections, and lets the cache
  effect stop synchronization and close the account database.

## Communication channel coverage

- Event detail communication actions now resolve phone and email contacts
  independently, so a primary phone does not hide an authorized email action.
- WhatsApp remains conditional on the selected phone contact's
  `WhatsAppEnabled` flag, and every launch continues to use `OutreachLog`
  launch semantics rather than claiming delivery.

## Ceremony detail operational context

- Cached ceremony detail now shows linked tasks and event-related operational
  risks alongside the independent lifecycle, client-confirmation, coverage,
  and readiness state breakdown.
- Risk rows retain their reason and suggested action; the detail view does not
  mutate authoritative risk state by merely displaying it.

## Colleague contact lifecycle

- Colleague contacts now support version-checked update and tombstone archive
  operations in addition to list/create.
- Phone normalization, duplicate-phone prevention, and one-primary-contact
  validation are applied on update as well as create.
- The nested API remains ADMIN-only for mutation, preserves idempotency and
  audit/sync evidence through the repository, and rejects contacts scoped to a
  different colleague.
- The cached ADMIN More surface now exposes contact edit and archive controls;
  assistants receive no colleague-management surface.

## Client important-date lifecycle

- Gregorian annual important dates now support version-checked update and
  tombstone archive operations through the nested client API.
- The client detail cache view exposes admin edit/archive controls while
  retaining the source-driven Gregorian month/day model and linked-series
  display.
- Mutation routing carries the owning client ID so nested requests remain
  correctly scoped through the offline outbox.

## Event detail editable-field seam

- The cached event projection now retains the authoritative editable event
  fields needed by the detail editor: event type, timing, timezone, location state, map,
  requirements, role-visible/internal notes, lifecycle, client confirmation,
  coverage requirement, and Calendar projection intent.
- ADMIN event edits are queued through the existing versioned offline outbox;
  the UI does not write directly to Sheets or Calendar and derived coverage
  and readiness remain server-owned.
- Client contact and important-date mutations are ADMIN-only at service and
  API boundaries; assistants retain authorized read projections.
- Local fixtures use fictional deterministic timestamps and notes so this seam
  is testable without a network request. Event projection mapping is covered
  by the sync transport tests.

## Client contact lifecycle

- Client profile update/archive now require the authenticated ADMIN user at
  the service boundary; audit identity is derived from that user rather than
  caller-supplied user ID/email fields.
- API client creation uses the explicit `create_for_user` ADMIN seam, while
  migration/intake retain a separate system/import creation path.
- Cached ADMIN client detail now supports editing authorized phone and email
  contacts through the versioned offline outbox, in addition to create and
  archive.
- Browser validation keeps phone values usable and preserves the
  `WhatsAppEnabled` flag only for phone contacts; authoritative duplicate and
  primary-contact rules remain server-owned.
- ASSISTANT client detail remains read-only and receives no contact mutation
  controls.

## Important-date edit completeness

- ADMIN important-date editing now carries the complete MVP Gregorian record:
  label, month/day, linked event series, and notes.
- The mutation remains versioned and nested under the owning client; the
  source-driven date model is unchanged and no recurrence date is invented in
  the browser.

## Client-contact primary status

- ADMIN contact create/edit forms now expose `isPrimary` while retaining the
  phone-only WhatsApp control.
- The browser queues the requested primary state, but duplicate-primary and
  contact-normalization enforcement remains authoritative in the backend.

## One-time ceremony creation timing

- ADMIN ceremony creation now accepts an optional local end time and converts
  it to the authoritative UTC payload using the configured `Asia/Kolkata`
  fixture timezone.
- If supplied, the end time must be after the start; confirmed-event
  completeness remains enforced by the backend, and Calendar projection stays
  disabled for newly queued tentative ceremonies.

## One-time ceremony authoritative details

- The ADMIN create form now captures optional maps URL, requirements,
  assistant-visible notes, and internal notes in the same queued event-create
  payload as the timing and location fields.
- These fields remain authoritative event inputs; readiness, coverage, and
  operational risk calculations are not performed or overridden by the form.

## Event type patch closure

- `eventTypeId` is now accepted by the authoritative event PATCH model and
  OpenAPI contract, validated against active `EventTypes`, and persisted as
  `EventTypeID`.
- Unknown or archived event types fail closed; the editor cannot silently
  report a successful local change that the backend would discard.

## Event timezone patch closure

- Event PATCH now accepts and persists a non-empty `timezone` alongside the
  UTC start/end values.
- Timezone changes are treated as material changes for confirmed ceremonies,
  preserving client follow-up and Calendar-projection reconciliation rules.

## Task blocking-state editing

- ADMIN task detail now exposes the authoritative `isBlocking` edit alongside
  status, waiting-on, and note fields.
- ASSISTANT task detail remains limited to lightweight progress fields; the
  blocking flag and archive control remain ADMIN-only.
- Assistant task progress mutations omit the admin-only blocking field from
  the offline payload, so the client cannot accidentally turn a hidden field
  into an unauthorized server mutation.
- Task archive remains ADMIN-only at both the service boundary and cached UI;
  assistants can update lightweight progress on their assigned tasks but cannot
  delete or archive them.

## Assignment role patch closure

- Assignment PATCH now accepts `assignedRole` for ADMIN-managed role
  corrections while retaining assignment status and assistant note updates.
- The role is an authoritative assignment field; derived event coverage and
  readiness remain server-calculated and are never client-writable.
- Ceremony detail now exposes the role field only to ADMIN users; assistants
  retain status and note editing for their own assignment only.

## Colleague metadata coverage

- ADMIN colleague create/edit forms now cover role description, seniority,
  area, notes, and record state, matching the authoritative colleague PATCH
  contract and the required FR-005 management fields.

## Recurring-series creation seam

- ADMIN users can now queue a recurring `EventSeries` definition from the
  cached More surface using the authoritative recurrence modes and JSON
  recurrence configuration.
- The form performs local shape validation only; recurrence dates, source
  coverage, and generation remain server/domain validated.
- This local create seam is available without Google credentials, while
  destructive reconciliation preview/approval remains API-configuration
  gated.
- Existing series can also queue idempotent occurrence generation locally;
  the configured transport maps that mutation to the authoritative
  `/event-series/{seriesId}/generate` endpoint.
- The cached series-create form exposes the authoritative default location,
  maps URL, requirements, duration, and coverage fields without requiring
  Google credentials.
- Series listing and health reads now stay inside `SeriesService`; recurrence
  API handlers no longer inspect worksheet-backed repository rows directly.
- Recurring-series detail reads now use the same admin-only `SeriesService`
  seam, so the future recurrence editor can load authoritative series state
  without reaching into worksheet coordinates.
- The unavailable recurrence service implements the same read seam and fails
  closed with the API’s controlled `503` response when no repository is configured.
- The unavailable recurrence service also implements the reconciliation preview
  and explicit-approval methods, so every recurrence route fails closed with
  the same controlled `503` response before external setup exists.
- The browser mutation transport rejects generic `EventSeries` updates before
  network access; series changes must use the preview/fingerprint approval seam
  or the explicit occurrence-generation endpoint.
- Internal operational-risk recalculation triggered by an assignment mutation
  is scoped to the changed event and directly related pairwise events; admin
  recalculation remains global. This prevents an assistant response from
  rewriting unrelated conflict/readiness records while preserving both sides
  of an affected operational warning.
- Event editing now sends explicit `null` values when optional authoritative
  fields are cleared, allowing location, maps, requirements, notes, timing, or
  event-type links to be removed instead of silently remaining unchanged.
- Client profile and important-date editors use the same explicit-null patch
  semantics for cleared optional profile, link, and notes fields.
- Colleague metadata and event-type catalog editors also send explicit `null`
  values when optional role, area, notes, or requirements fields are cleared.
- Assignment assistant notes and task waiting/note context now support explicit
  clearing through the same nullable patch semantics; required assignment roles
  remain non-empty.
- OpenAPI PATCH schemas now explicitly declare these clearable fields as
  nullable, matching backend Pydantic models and frontend outbox payloads.
- New series creation now rejects archived/deleted clients and event types,
  matching one-time ceremony reference validation; existing historical series
  are not rewritten by this check.

The OpenAPI `EventSeriesInput` now explicitly includes duration, location, map,
and default-requirements fields already supported by the backend and sheet
model.

## Session-boundary synchronization safety

- The authenticated workspace loader now checks its cancellation boundary after
  bootstrap, fixture seeding, cache rendering, background delta reconciliation,
  and outbox flushing.
- Logout, account changes, and role changes therefore cannot leave a stale
  workspace continuing to synchronize or submit queued mutations after its
  database has been closed.
