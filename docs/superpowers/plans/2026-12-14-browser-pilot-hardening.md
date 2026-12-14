# Browser Pilot Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the browser-only Drive-file pilot safe, testable, and ready for one consolidated real-account acceptance session while deferring the full Sheets/FastAPI product roadmap.

**Architecture:** Keep React/Vite, Dexie, Web Crypto, Google Identity, Picker, and Drive as the pilot architecture. Treat Drive files as encrypted, untrusted transport; enforce workspace, assistant, authorization-version, projection-expiry, and request-id invariants locally before any state change. Use fake file stores for nearly all development and reserve real Google tests for ACL, deployed-origin, and end-to-end acceptance evidence.

**Tech Stack:** React + TypeScript + Vite, Dexie/IndexedDB, Zod, Web Crypto, Google Drive/Picker, Vitest, Testing Library, Playwright.

**Spec:** `docs/26_SERVERLESS_PILOT_DESIGN.md`, `docs/27_ADR_SERVERLESS_AUTHORIZATION.md`, `docs/24_OPERATIONS_RUNBOOK.md`, `docs/30_DETAILED_PENDING_TASKLIST.md`.

## Global Constraints

- Google credentials, passphrases, private keys, and client data must not be placed in GitHub Pages assets.
- A writable Drive request channel is untrusted input; encryption to the admin key is not by itself sender authentication.
- Assistant projections use explicit field allowlists and never include admin/internal fields.
- Suggestions never mutate authoritative state automatically.
- Offline revocation cannot erase data already downloaded to a device; document this limitation.
- Preserve IndexedDB cache-first reads, offline outbox, idempotency, dataset generation, expiry, and authorization-version checks.
- Do not introduce a backend, datastore, AppSheet, Apps Script, or new Google scope for the pilot.
- Use fictional/demo records for local and live pilot verification.

## Review Focus

- Unexpected master fields must not enter assistant projections — test an event containing `internalNotes`, `requestHistory`, and an unknown future field.
- A request from another assistant or workspace must be rejected — test identity and workspace mismatch before approval.
- A failed or ambiguous Drive write must not be reported as a successful mutation — test provider failure and retry behavior.
- Dataset replacement must remove records from every populated cache store atomically — test clients, contacts, colleagues, events, assignments, tasks, series, and sync state.
- Revocation messaging must distinguish online denial from already-downloaded offline data — test expired, revoked, and offline projection states.

---

### Task 1: Establish pilot threat model and protocol invariants

**Files:**
- Create: `docs/31_PILOT_THREAT_MODEL.md`
- Modify: `docs/27_ADR_SERVERLESS_AUTHORIZATION.md`
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Test: `frontend/src/domain/pilotApproval.test.ts`, `frontend/src/domain/pilotWorkspace.test.ts`

**Interfaces:**
- Produces the canonical pilot invariants used by Tasks 2–5: `workspaceId`, `assistantId`, `recipient`, `authorizationVersion`, `datasetGeneration`, `expiresAt`, and durable `requestId`.

- [ ] **Step 1: Document trust boundaries.** Record the admin device, assistant device, encrypted master file, projection file, request channel, Picker, Drive ACLs, IndexedDB, and offline state. Explicitly document which component can authenticate, encrypt, read, write, approve, or revoke.
- [ ] **Step 2: Document limitations.** State that encryption does not authenticate a writable channel by itself and that remote revocation cannot erase data already downloaded or screenshotted offline.
- [ ] **Step 3: Add invariant tests.** Pin rejection behavior for wrong workspace, inactive assistant, mismatched recipient, expired projection, and authorization-version mismatch.
- [ ] **Step 4: Run focused tests.** `cd frontend && npm test -- --run src/domain/pilotApproval.test.ts src/domain/pilotWorkspace.test.ts`.
- [ ] **Step 5: Commit.** `docs: define browser pilot trust boundaries`.

**Exit criteria:** The runbook and tests agree on what the pilot guarantees and what it explicitly cannot guarantee.

### Task 2: Enforce explicit assistant projection allowlists

**Files:**
- Modify: `frontend/src/sync/pilotProjection.ts`
- Modify: `frontend/src/sync/pilotBootstrap.ts`
- Test: `frontend/src/sync/pilotProjection.test.ts`, `frontend/src/sync/pilotBootstrap.test.ts`

**Interfaces:**
- `publishAssistantProjection(...)` continues to return `AssistantProjection`, but its `events`, `assignments`, and `tasks` contain only approved assistant-visible fields.
- `bootstrapPilotProjection(...)` rejects invalid projection records before mutating IndexedDB.

- [ ] **Step 1: Add failing allowlist tests.** Include internal notes, request history, arbitrary unknown properties, wrong assignment ownership, and tasks unrelated to the assistant’s assignments. Assert that the resulting projection contains only approved fields.
- [ ] **Step 2: Define allowlist mappers.** Add focused mappers in `pilotProjection.ts` for event, assignment, and task records. Preserve only the fields required by assistant Today/This Week and assignment confirmation.
- [ ] **Step 3: Reject malformed records.** Require string IDs, valid ownership references, supported status values, and matching workspace/dataset metadata.
- [ ] **Step 4: Add bootstrap validation tests.** Verify malformed records cause zero writes and that unknown fields are never persisted into authorized cache stores.
- [ ] **Step 5: Run focused tests.** `cd frontend && npm test -- --run src/sync/pilotProjection.test.ts src/sync/pilotBootstrap.test.ts`.
- [ ] **Step 6: Commit.** `fix: enforce assistant projection field allowlists`.

**Exit criteria:** A future field added to the admin master cannot silently leak into an assistant projection.

### Task 3: Make projection replacement atomic and complete

**Files:**
- Modify: `frontend/src/sync/pilotBootstrap.ts`
- Modify: `frontend/src/sync/pilotProjection.ts`
- Modify: `frontend/src/db/database.ts` only if a schema/index change is required
- Test: `frontend/src/sync/pilotBootstrap.test.ts`, `frontend/src/db/database.test.ts`

**Interfaces:**
- `bootstrapPilotProjection(...)` replaces all projection-owned stores in one Dexie transaction when `datasetGeneration` changes.
- `lockPilotCache(...)` clears all authorized projection stores, not only the initial event stores.

- [ ] **Step 1: Add failing replacement tests.** Seed old clients, client details, colleagues, colleague contacts, events, assignments, tasks, series, and sync state; bootstrap a new dataset; assert removed records are gone and new records are present.
- [ ] **Step 2: Include all tables in the transaction.** Ensure `clientDetails`, `colleagues`, `colleagueDetails`, and `eventSeries` are included in the transaction table list and replacement clear set.
- [ ] **Step 3: Test rollback.** Force a malformed incoming record midway through replacement and assert old cache remains usable or is deterministically cleared according to the chosen failure policy; never leave a mixed dataset silently.
- [ ] **Step 4: Test cache lock.** Assert logout, revocation, and expiry clear every authorized store and sync state.
- [ ] **Step 5: Run focused tests.** `cd frontend && npm test -- --run src/sync/pilotBootstrap.test.ts src/db/database.test.ts`.
- [ ] **Step 6: Commit.** `fix: make pilot cache replacement atomic`.

**Exit criteria:** Dataset changes, logout, and revocation cannot leave stale records in an authorized cache.

### Task 4: Bind request-channel identity and define write safety

**Files:**
- Modify: `frontend/src/domain/pilotRequests.ts`
- Modify: `frontend/src/domain/pilotApproval.ts`
- Modify: `frontend/src/api/pilotDrive.ts`
- Modify: `frontend/src/sync/pilotRequestOutbox.ts`
- Test: `frontend/src/domain/pilotRequests.test.ts`, `frontend/src/domain/pilotApproval.test.ts`, `frontend/src/api/pilotDrive.test.ts`, `frontend/src/sync/pilotRequestOutbox.test.ts`

**Interfaces:**
- Extend `PilotRequestFile` metadata with a workspace binding and an assistant binding or assistant public-key fingerprint.
- `readPilotRequests(...)` returns only requests whose decrypted identity matches the request-channel binding.
- `approveConfirmation(...)` remains the authoritative pure decision function and rejects cross-workspace/cross-assistant requests.

- [ ] **Step 1: Add failing trust tests.** Test an encrypted request carrying a different assistant ID, workspace ID, recipient, or request key fingerprint. Assert rejection before any master mutation.
- [ ] **Step 2: Add channel-binding metadata.** Create the request channel with a stable assistant/workspace binding and store only non-secret metadata in Drive app properties/file metadata.
- [ ] **Step 3: Validate on read and approval.** Treat every request-file value as hostile; validate version, workspace, assistant, assignment ownership, expected version, and request ID.
- [ ] **Step 4: Model ambiguous writes.** Extend the file-store seam or request service so a timeout after a write is represented as `WRITE_OUTCOME_UNKNOWN`, not success. Retry only after a read/reconciliation check.
- [ ] **Step 5: Test duplicate and concurrent behavior.** Simulate two appenders reading the same request file, duplicate request IDs, lost responses, and retry after an unknown result. Do not silently claim that whole-file read/modify/write is concurrency-safe.
- [ ] **Step 6: Choose pilot constraint if needed.** If the Drive API seam cannot guarantee concurrent append safety, document the pilot as single-assistant/single-writer for the request channel or change the file layout before live use.
- [ ] **Step 7: Run focused tests.** `cd frontend && npm test -- --run src/domain/pilotRequests.test.ts src/domain/pilotApproval.test.ts src/api/pilotDrive.test.ts src/sync/pilotRequestOutbox.test.ts`.
- [ ] **Step 8: Commit.** `fix: bind pilot requests to assistant and workspace`.

**Exit criteria:** Invalid requests cannot be approved, duplicate requests are idempotent, and ambiguous Drive writes are visible rather than falsely reported as successful.

### Task 5: Connect the local pilot core loop

**Files:**
- Modify: `frontend/src/sync/pilotBootstrap.ts`
- Modify: `frontend/src/sync/pilotRequestOutbox.ts`
- Modify: `frontend/src/app/App.tsx`
- Modify: `frontend/src/components/PilotAdminReview.tsx`
- Modify: `frontend/src/components/PilotAssistantAccess.tsx`
- Test: `frontend/src/app/App.test.tsx`, `frontend/e2e/pilot-two-account.spec.ts`, create `frontend/e2e/pilot-local-loop.spec.ts`

**Interfaces:**
- Assistant Today/This Week reads the unlocked projection cache.
- Admin review reads pending requests through a file-store boundary and publishes the refreshed projection only after the master decision succeeds.

- [ ] **Step 1: Add failing local-loop E2E.** Use a fake file store and fictional data to submit one assignment-confirmation request, approve it, refresh the projection, and verify the assistant sees the updated assignment.
- [ ] **Step 2: Connect assistant projection state.** Route assistant screens to projection-backed Dexie records without changing admin behavior.
- [ ] **Step 3: Connect admin review state.** Show pending/approved/rejected/stale/duplicate states and actionable errors.
- [ ] **Step 4: Handle partial success.** If master approval succeeds but projection publication fails, show a retryable “projection pending” state and do not claim the assistant is updated.
- [ ] **Step 5: Verify role isolation.** Assert admin-only controls and internal fields are absent from assistant screens and assistant cache.
- [ ] **Step 6: Run local loop tests.** `cd frontend && xvfb-run -a npx playwright test e2e/pilot-local-loop.spec.ts --reporter=line`.
- [ ] **Step 7: Commit.** `feat: connect local pilot approval loop`.

**Exit criteria:** The complete admin↔assistant workflow works locally with fake storage and is covered by a repeatable browser test.

### Task 6: Recovery, usability, and release-candidate hardening

**Files:**
- Modify: `frontend/src/sync/pilotBootstrap.ts`, `frontend/src/sync/pilotRequestOutbox.ts`, `frontend/src/app/App.tsx`
- Modify: `frontend/src/app/styles.css`
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Create: `scripts/audit_frontend_assets.mjs`
- Test: `frontend/src/sync/pilotBootstrap.test.ts`, `frontend/src/sync/pilotRequestOutbox.test.ts`, `frontend/e2e/pilot-two-account.spec.ts`, create `frontend/e2e/pilot-recovery.spec.ts`

- [ ] **Step 1: Add failure tests.** Cover missing file, malformed ciphertext, wrong passphrase, expired projection, revoked assistant, quota/storage failure, reload during outbox retry, and account switching.
- [ ] **Step 2: Improve user-facing states.** Every failure must explain whether the user should retry, reconnect, contact the admin, or reselect a file. Do not promise recovery of a forgotten passphrase.
- [ ] **Step 3: Test mobile/accessibility behavior.** Add keyboard/focus checks, readable error states, narrow viewport checks, and first-load progress coverage.
- [ ] **Step 4: Audit build assets.** `scripts/audit_frontend_assets.mjs` must fail if built files contain private-key markers, passphrase labels/values, OAuth tokens, or known non-fictional client data.
- [ ] **Step 5: Review Panchangam bundle size.** Measure first-load and cache-hit behavior; decide whether to lazy-load or split the 10-year source export without weakening the local cache contract.
- [ ] **Step 6: Update runbook.** Record the actual limitation that downloaded offline data cannot be remotely erased and define projection expiry/key-rotation/reissue procedures.
- [ ] **Step 7: Run full local gate.**
  ```bash
  .venv/bin/python scripts/validate_contracts.py
  .venv/bin/python -m pytest -q backend/tests tests/contracts
  cd frontend
  npm run lint
  npm run typecheck
  npm run test
  npm run build
  xvfb-run -a npm run test:e2e
  node ../scripts/audit_frontend_assets.mjs
  ```
- [ ] **Step 8: Commit.** `chore: harden browser pilot release candidate`.

**Exit criteria:** Local failures are recoverable or explicitly documented, the build contains no secrets/real data, and all local gates pass against one candidate commit.

### Task 7: One consolidated high-impact live acceptance session

**Files:**
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Modify: `docs/30_DETAILED_PENDING_TASKLIST.md`
- Create: `docs/pilot-evidence/YYYY-MM-DD-live-acceptance.md` with secrets, tokens, and passphrases excluded

- [ ] **Step 1: Verify deployed origin.** Record commit, Pages URL, date, browser, and role; do not record credentials.
- [ ] **Step 2: Verify ACLs.** Assistant attempts master read, projection write, and request-channel write using dedicated pilot files.
- [ ] **Step 3: Verify complete workflow.** Assistant submits one request offline, reconnects, admin approves, assistant refreshes projection.
- [ ] **Step 4: Verify idempotency.** Replay the same request and record one decision/one state change.
- [ ] **Step 5: Verify revocation/expiry.** Revoke or expire a dedicated pilot projection and record online denial versus residual offline data limitation.
- [ ] **Step 6: Record go/no-go.** Accept, fix locally, or stop the pilot based on security/data-loss outcomes.

**Exit criteria:** Live evidence is recorded against the candidate commit; no critical privacy, authorization, or silent-data-loss issue remains unresolved.

### Task 8: Limited pilot observation

**Files:**
- Modify: `docs/24_OPERATIONS_RUNBOOK.md`
- Create: `docs/pilot-evidence/YYYY-MM-DD-pilot-review.md`

- [ ] **Step 1: Select 2–3 pilot users and fictional/non-production records.**
- [ ] **Step 2: Observe daily Home, Today, This Week, Panchangam, and request flows.**
- [ ] **Step 3: Record stale projections, missed requests, confusing states, manual workarounds, and recovery events.**
- [ ] **Step 4: Fix critical defects immediately and rerun only affected gates.**
- [ ] **Step 5: Review after an agreed observation period.** Two weeks is a useful target, not a reason to delay a critical fix.
- [ ] **Step 6: Commit a go/no-go decision and deferred v1.2 backlog.**

**Exit criteria:** A documented pilot decision exists, with unresolved risks and next-phase work explicitly listed.

## Deferred from this plan

The following remain outside the pilot hardening cycle unless pilot evidence makes
them necessary: authoritative Sheets CRUD, Cloud Run production composition,
Calendar projection, full recurrence generation, Forms intake, legacy migration
apply, advanced analytics, payments, and rich workflow/checklist engines.

## Terra review incorporated

The plan was reviewed by the Terra model agent. Its material changes were:

- security/data-integrity work precedes UI expansion;
- explicit projection allowlists replace broad record copies;
- request-channel identity binding and whole-file write concurrency are treated
  as live-risk boundaries;
- cache replacement includes every populated Dexie store;
- revocation limitations are documented rather than overstated;
- the two-account result is retained as owner-reported evidence, not repeated
  unnecessarily;
- only one consolidated live acceptance session is requested from the owner.

