# Serverless Pilot Completion Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete a two-account browser-only pilot in which an assistant reads an encrypted least-privilege projection, submits an assignment confirmation offline, and an admin reviews and applies it to encrypted master state.

**Architecture:** GitHub Pages serves the React application and public configuration. Google OAuth, Google Picker, and Drive file permissions provide the identity and per-file access boundary. Encrypted Drive files hold the master, assistant projection, and assistant request channel. The admin browser is the sole authoritative writer during the pilot. No FastAPI, Cloud Run, service account, or frontend secret is required at runtime.

**Tech Stack:** React, TypeScript, Vite, Dexie, Web Crypto API, Google Identity Services, Google Picker, Google Drive REST API, Vitest, Testing Library, Playwright.

**Spec:** `docs/26_SERVERLESS_PILOT_DESIGN.md`, refined by this plan. The original product constraints remain in `docs/00_MASTER_HANDOFF.md` and `docs/13_IMPLEMENTATION_PLAN.md`.

## Global Constraints

- GitHub Pages hosts static assets and public configuration only.
- Passwords, passphrases, OAuth tokens, private keys, client data, and ciphertext contents must not be committed or published.
- Keep the Google OAuth scope at `https://www.googleapis.com/auth/drive.file`.
- Use Google Picker before reading an assistant-shared Drive file.
- The admin device is the only authoritative writer during the pilot.
- Google Drive is storage and synchronization transport. The browser application remains the operational interface.
- Use fictional data for all tests and live pilot records.
- Assistant, lifecycle, client-confirmation, readiness, task, and operational-risk states remain separate.
- Assistant projections exclude master-only records and internal notes.
- Mutation requests remain idempotent and carry expected record versions.
- A suggestion or projection refresh never silently applies an authoritative mutation.

## Review Focus

- A wrong passphrase, wrong workspace, or wrong file purpose must fail authenticated decryption and must not populate IndexedDB. Test through `PilotAssistantAccess` and `pilotEncryption`.
- A Drive file shared to another Google account must be selected through Picker before direct file reads. Test Picker cancellation, selected-file metadata, and a direct 404.
- A replayed request must produce one accepted request record and one master version increment. Test duplicate request IDs in the admin approval service.
- A stale request must remain reviewable and must not change master state. Test expected-version mismatch and retry after projection refresh.
- Removing an assistant’s Drive permission must prevent new projection/request reads, while documenting that previously cached plaintext cannot be remotely erased. Test permission loss as a live manual case and cache expiry locally.

## Current baseline and deliberate refinements

The repository already proves the frontend shell, Dexie cache, offline outbox, contracts, FastAPI foundation, local authorization projections, authenticated encrypted envelopes, Drive creation, named-user sharing, Google Picker loading, and two-account projection unlock. The current `pilotRequests.ts` seam uses a shared symmetric key and is not yet wired to UI or authoritative state. It remains a local test seam until Task 2 replaces it with admin public-key encryption.

This plan keeps the backend code available for the original architecture and existing tests, while making the browser-only pilot an explicit runtime mode. It does not claim that client-side authorization has the tamper resistance of a trusted backend.

### Task 1: Record the serverless pilot decision and contracts

**Files:**
- Modify: `docs/26_SERVERLESS_PILOT_DESIGN.md`
- Create: `docs/27_ADR_SERVERLESS_AUTHORIZATION.md`
- Create: `contracts/serverless_pilot.yaml`
- Test: `scripts/validate_contracts.py` or a new contract test under `tests/contracts/`

**Interfaces:**
- Produces canonical envelopes for `WorkspaceManifest`, `AssistantProjection`, `MutationRequest`, `MutationDecision`, and `PilotKeyMetadata`.
- Defines file purposes exactly as `master`, `assistant-projection`, and `assistant-requests`.
- Defines request states exactly as `QUEUED`, `SUBMITTED`, `APPROVED`, `REJECTED`, `STALE`, and `REVOKED`.

- [ ] Write the failing contract tests for required object fields, file purposes, request states, and the absence of plaintext secret fields.
- [ ] Document the Drive ACL model, Picker requirement, one-admin-writer restriction, cache limitations, and the decision to use admin public-key encryption for requests.
- [ ] Revise the pilot design wording from “signed projection” to “authenticated encrypted projection” because digital signatures are deferred from the pilot.
- [ ] Add the canonical YAML contract and make the validator parse it.
- [ ] Run `./.venv/bin/python scripts/validate_contracts.py` and the focused contract tests.
- [ ] Commit `docs: define serverless pilot contracts`.

### Task 2: Replace the shared request passphrase with admin public-key encryption

**Files:**
- Create: `frontend/src/domain/pilotKeys.ts`
- Create: `frontend/src/domain/pilotKeys.test.ts`
- Modify: `frontend/src/domain/pilotEncryption.ts`
- Modify: `frontend/src/domain/pilotRequests.ts`
- Modify: `frontend/src/domain/pilotRequests.test.ts`

**Interfaces:**
- `createAdminRequestKeyPair(): Promise<{ publicKeyJwk: JsonWebKey; privateKey: CryptoKey }>`
- `encryptRequestForAdmin(publicKeyJwk: JsonWebKey, request: PilotMutationRequest): Promise<PilotEnvelope & { wrappedKey: number[] }>`
- `decryptRequestAsAdmin(privateKey: CryptoKey, workspaceId: string, envelope: PilotEnvelope): Promise<PilotMutationRequest>`
- The admin private key is encrypted with the admin workspace key before local persistence. The assistant receives only `publicKeyJwk` in its projection.
- The envelope carries an AES-GCM IV, ciphertext, AAD context, and RSA-OAEP-wrapped content key. Digital signatures remain deferred.

- [ ] Test that an assistant can encrypt a request with the public key and that only the admin private key decrypts it.
- [ ] Test that a wrong workspace, altered ciphertext, wrong file purpose, and wrong private key fail.
- [ ] Test that the private key is never returned in projection data or serialized request records.
- [ ] Implement RSA-OAEP key wrapping plus AES-GCM request payload encryption using Web Crypto.
- [ ] Replace the shared-passphrase request read/write path with the public-key request path.
- [ ] Run focused crypto tests, `npm run lint`, and `npm run typecheck`.
- [ ] Commit `feat: protect pilot requests with admin public key`.

### Task 3: Create and persist the request channel

**Files:**
- Modify: `frontend/src/api/pilotDrive.ts`
- Modify: `frontend/src/components/PilotAssistantAccess.tsx`
- Create or modify: `frontend/src/components/PilotAdminPilotSetup.tsx`
- Test: `frontend/src/api/pilotDrive.test.ts` and component tests

**Interfaces:**
- `createPilotDrive(...).create(...)` stores `purpose`, `workspaceId`, `recipient`, and key metadata in Drive `appProperties`.
- `share(fileId, email, role)` supports `reader` for projections and `writer` for request files.
- The request file is initialized as an encrypted empty request collection and shared only with the named assistant as writer. Because `drive.file` is per-file, the assistant selects both the projection and request file through Picker before direct API reads or writes.

- [ ] Test request-file creation metadata and writer permission payload.
- [ ] Add an admin setup form for assistant email and projection/request file creation.
- [ ] Generate the admin request key pair once per workspace and include only the public JWK in the projection. Encrypt the private JWK with the admin workspace key.
- [ ] Store only non-secret file IDs, workspace IDs, salts, and public key metadata locally.
- [ ] Add clear UI states for created, already exists, permission failure, and retryable failure.
- [ ] Run frontend tests and build.
- [ ] Commit `feat: create encrypted pilot request channel`.

### Task 4: Load the authorized projection into the assistant cache

**Files:**
- Create: `frontend/src/sync/pilotBootstrap.ts`
- Create: `frontend/src/sync/pilotBootstrap.test.ts`
- Modify: `frontend/src/components/PilotAssistantAccess.tsx`
- Modify: `frontend/src/db/database.ts`
- Modify: `frontend/src/app/App.tsx`

**Interfaces:**
- `bootstrapPilotProjection(db, projection, identity): Promise<void>` atomically clears the prior pilot dataset, writes authorized summaries/details, assignments, tasks, sync identity, and dataset generation.
- The projection mapper rejects admin-only fields and unknown dataset generations.

- [ ] Test that a valid projection renders the assistant’s Today and This Week views from IndexedDB without a network call.
- [ ] Test that internal notes, unrelated clients, master assignments, and request history are not cached.
- [ ] Test dataset-generation replacement and stale record-version rejection.
- [ ] Make successful projection unlock call the bootstrap transaction.
- [ ] Resolve the current Google Drive account with `about.get` and require the projection recipient to match the authorized account before caching records.
- [ ] Make failed decryption or malformed projection leave the previous cache unchanged.
- [ ] Run frontend tests and Playwright shell coverage.
- [ ] Commit `feat: bootstrap assistant cache from encrypted projection`.

### Task 5: Implement assistant assignment confirmation and offline request outbox

**Files:**
- Create: `frontend/src/sync/pilotRequestOutbox.ts`
- Create: `frontend/src/sync/pilotRequestOutbox.test.ts`
- Modify: `frontend/src/domain/pilotRequests.ts`
- Modify: `frontend/src/components/PilotAssistantAccess.tsx`
- Modify: `frontend/src/app/App.tsx`

**Interfaces:**
- `enqueuePilotRequest(db, request): Promise<PendingMutation>` uses the existing outbox identity and idempotency behavior.
- `flushPilotRequest(store, adminPublicKey, request): Promise<"SUBMITTED" | "RETRY" | "NEEDS_REVIEW">` reads the encrypted request collection, appends one request, and writes the complete encrypted file.

- [ ] Test offline enqueue, reload persistence, duplicate request IDs, bounded retry, and request-file write failures.
- [ ] Require Picker selection of the request file before the first request write and retain only its file ID locally.
- [ ] Test that assistant UI exposes only confirmation/status-note actions for assigned records.
- [ ] Test that the assistant cannot change event time, client, colleague, internal notes, or readiness fields.
- [ ] Add request status text that distinguishes queued, submitted, approved, rejected, stale, and retry-needed states.
- [ ] Run the full frontend suite and the offline Playwright flow.
- [ ] Commit `feat: submit encrypted assistant mutations offline`.

### Task 6: Implement the admin request review and approval loop

**Files:**
- Create: `frontend/src/domain/pilotReview.ts`
- Create: `frontend/src/domain/pilotReview.test.ts`
- Create: `frontend/src/components/PilotAdminReview.tsx`
- Modify: `frontend/src/app/App.tsx`
- Modify: `frontend/src/domain/pilotApproval.ts`

**Interfaces:**
- `readPendingPilotRequests(...)` decrypts requests with the admin private key.
- `reviewPilotRequest(master, request, decision): ApprovalResult` returns an explicit decision and updated master state.
- Accepted request IDs are stored in the master’s processed-request ledger before projection regeneration.

- [ ] Test approval, rejection, duplicate replay, stale version, revoked assistant, wrong workspace, and unsupported mutation type.
- [ ] Test that approval increments the authoritative assignment version exactly once.
- [ ] Add an admin review queue with explicit Approve and Reject actions and reason text for every non-approved state.
- [ ] Ensure review actions never run from a display-only suggestion.
- [ ] Run domain tests, frontend tests, and the admin review Playwright flow.
- [ ] Commit `feat: review and apply pilot assistant requests`.

### Task 7: Regenerate projections and handle revocation

**Files:**
- Create: `frontend/src/sync/pilotProjection.ts`
- Create: `frontend/src/sync/pilotProjection.test.ts`
- Modify: `frontend/src/components/PilotAdminReview.tsx`
- Modify: `frontend/src/components/PilotAssistantAccess.tsx`
- Modify: `docs/26_SERVERLESS_PILOT_DESIGN.md`

**Interfaces:**
- `publishAssistantProjection(master, membership): Promise<void>` writes only the assistant’s authorized records and current dataset generation.
- Projection metadata includes an expiry timestamp and authorization version.
- `isProjectionUsable(metadata, now): boolean` rejects expired or revoked projections before decrypting content.

- [ ] Test that an approved assignment appears in the next projection and a rejected request does not.
- [ ] Test that historical completed events are not rewritten by projection refresh.
- [ ] Test expiry, authorization-version mismatch, and revoked membership behavior.
- [ ] Add explicit admin “Publish projection” feedback and retry behavior.
- [ ] Add assistant cache lock/clear behavior for expired or revoked access. Document limits of previously downloaded plaintext.
- [ ] Run full frontend tests and the projection refresh Playwright flow.
- [ ] Commit `feat: refresh and revoke pilot projections`.

### Task 8: Complete the reproducible two-account pilot test

**Files:**
- Create: `frontend/tests/pilot-two-account.spec.ts`
- Modify: `playwright.config.ts` if needed
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Modify: `docs/26_SERVERLESS_PILOT_DESIGN.md`

- [ ] Run the admin setup with fictional data.
- [ ] Verify admin master creation and unlock.
- [ ] Verify named assistant projection and request-file sharing through Drive ACL.
- [ ] Verify assistant must use Picker for both files and cannot open the master file.
- [ ] Verify assistant projection unlock and cache-first Today rendering.
- [ ] Disconnect the network, confirm an assignment, and verify the local outbox.
- [ ] Reconnect, submit the encrypted request, approve it as admin, and publish the refreshed projection.
- [ ] Verify duplicate submission, stale version, revoked permission, and wrong-passphrase cases.
- [ ] Record exact commands, browser origins, OAuth scopes, and outcomes. Mark any manual external step `PROVEN` or `NOT YET VERIFIED`.
- [ ] Commit `test: prove serverless two-account pilot`.

### Task 9: GitHub Pages pilot deployment and hardening

**Files:**
- Modify: `infra/github/pages.yml`
- Modify: `frontend/.env.example`
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Modify: `docs/26_SERVERLESS_PILOT_DESIGN.md`

- [ ] Add production origin configuration without embedding private data or secrets.
- [ ] Add the production GitHub Pages origin to OAuth and restricted Picker-key configuration.
- [ ] Verify CSP includes Google Identity Services, Google APIs, Picker, and `docs.google.com` only where required.
- [ ] Verify source maps, build output, logs, and error messages do not expose passphrases, tokens, ciphertext contents, or private keys.
- [ ] Run lint, typecheck, unit tests, build, and local Playwright against the deployed static site. Record the real two-account OAuth flow as a manual smoke because Google sign-in remains an external interactive step.
- [ ] Commit `chore: harden serverless pilot deployment`.

## Explicitly deferred

These remain outside this plan:

- full CRUD product completion;
- Google Sheets operational source-of-truth integration;
- Calendar projection;
- Panchangam import and recurrence generation;
- Forms intake and legacy migration apply;
- production payments, invoices, analytics, messaging, and route optimization;
- multi-admin concurrent authoritative writes;
- generalized cryptographic audit signatures and remote deletion of cached plaintext.

## Exit criteria

The pilot is complete only when all of the following are evidenced:

- the assistant sees only its projection and authorized cached records;
- the assistant cannot read the encrypted master through Drive or Picker;
- the assistant can submit an assignment confirmation offline;
- the admin can approve or reject it explicitly;
- approval is idempotent and version-checked;
- regenerated projection preserves overrides and reflects the approved result;
- revocation prevents new reads and locks the local cache after expiry;
- all local checks and the two-account Playwright/manual smoke are recorded;
- no credentials, passphrases, private keys, or client data are present in GitHub Pages output or the repository.
