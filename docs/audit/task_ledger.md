# Vadhiyar Calendar — Systematic Bug Audit and Repair

## 1. Project context

Working directory:

`~/Documents/Research/vadhiyar_calendar`

Repository:

https://github.com/mrgkumar/vadhiyar-calendar

Production application:

https://mrgkumar.github.io/vadhiyar-calendar/

Work with the existing repository and preserve its architecture.

## 2. Objective

Perform a comprehensive audit of the application, identify actual bugs, fix their root causes, and verify the fixes through reproducible tests.

Do not stop at generating an audit report. Implement fixes for confirmed defects.

Follow this workflow:

```text
Understand
    ↓
Inspect
    ↓
Reproduce
    ↓
Identify root cause
    ↓
Implement smallest safe fix
    ↓
Test
    ↓
Check regressions
    ↓
Document
```

## 3. Non-negotiable architectural constraints

- GitHub Pages is the only application hosting platform.
- No application backend or server.
- No additional paid infrastructure.
- No Firebase, Supabase or server-side database.
- Preserve client-side encryption.
- Preserve Google Drive integration.
- Preserve local-first operation and offline functionality.
- Preserve existing user data and backward compatibility.
- Do not broaden Google OAuth permissions.
- Do not expose credentials, access tokens, encryption keys or passphrases.
- Do not remove existing functionality merely to make tests pass.
- Do not deploy or push changes without explicit approval.

## 4. Establish the baseline

Before modifying anything:

1. Read AGENTS.md and all relevant architecture and specification documents.
2. Inspect the repository structure and current Git status.
3. Identify uncommitted changes and preserve them.
4. Identify the actual application entry points, dependencies and build system.
5. Understand the data model and synchronization architecture.
6. Run the existing build, lint, type-check and test commands.
7. Record existing failures and warnings.
8. Identify critical functionality and its current test coverage.

Do not assume that the documentation accurately represents the implementation. Verify against the source code.

## 5. Audit areas

### A. Application correctness

Inspect for:

- Incorrect state transitions.
- Stale React state and closures.
- Incorrect useEffect dependencies.
- Race conditions.
- Duplicate event listeners.
- Memory leaks.
- Unhandled promises.
- Invalid assumptions about nullable values.
- Incorrect loading and error states.
- Duplicate submissions.
- Inconsistent application state.
- Navigation and browser back-button failures.
- Incorrect behavior after page refresh.

### B. Panchangam and calendar calculations

Audit:

- Sunrise-to-next-sunrise day boundaries.
- Civil date versus traditional Panchangam date.
- Time zones and UTC conversions.
- Month and year transitions.
- Leap years.
- Multiple Tithi, Nakshatra, Yoga and Karana transitions within a day.
- Transitions occurring after midnight.
- Solar month transitions and Sankranti.
- Vākya Panchangam calculation boundaries.
- Festival and observance assignment.
- Śrāddha Tithi selection.
- Sankalpam generation.
- Sanskrit, Tamil, Telugu and other supported language mappings.
- Consistency between calendar, Panchangam, timeline and Sankalpam views.

Distinguish astronomical calculation errors from traditional rule differences.

Do not change religious or calendrical rules without documented evidence and appropriate reference cases.

### C. Google authentication and Drive integration

Inspect:

- OAuth token expiration.
- Reconnection behavior.
- Account switching.
- Cancelled authorization.
- Missing permissions.
- Revoked permissions.
- Google Drive API error handling.
- HTTP 401, 403, 404, 429 and 5xx responses.
- Retry behavior and exponential backoff.
- Duplicate file creation.
- Incorrect file selection.
- Workspace identity validation.
- Assistant projection and request channel association.
- Authorization version and expiry checks.

Evaluate whether Google Picker can be eliminated using the existing `drive.file` scope and Drive REST API.

Treat Picker elimination as a separate investigation. Do not remove the existing working Picker flow until an alternative has been verified using two independent Google accounts.

### D. Offline functionality and synchronization

Inspect:

- IndexedDB initialization and migrations.
- Cache invalidation.
- Account-specific cache isolation.
- Incremental synchronization.
- Duplicate records.
- Deleted records and tombstones, where implemented.
- Pending offline mutations.
- Interrupted synchronization.
- Out-of-order updates.
- Concurrent edits.
- Network loss during writes.
- Unknown write outcomes.
- Idempotency.
- Recovery after browser restart.
- Recovery after storage quota errors.
- Consistency between local and remote state.

Verify that a failed synchronization cannot silently destroy valid local or remote data.

### E. Security and privacy

Inspect:

- Client-side encryption and decryption.
- Key derivation.
- Random number generation.
- Nonce or IV reuse.
- Authenticated encryption.
- Encryption context and workspace binding.
- Sensitive information in browser storage.
- Sensitive information in logs and URLs.
- Cross-account data leakage.
- Unauthorized assistant access.
- Privilege escalation.
- Expired or revoked access.
- Cross-site scripting.
- Unsafe HTML rendering.
- Dependency vulnerabilities.
- Unsafe handling of imported data.

Verify that an assistant cannot access the administrator's encrypted master workspace through the application.

Distinguish application-level access controls from Google Drive permissions. Do not claim that a UI restriction constitutes a security boundary.

### F. Business logic

Inspect all implemented workflows, including:

- Ceremony scheduling.
- Recurring ceremonies.
- Task management.
- Assistant assignments.
- Assignment confirmation.
- Calendar projection.
- Cancellation and rescheduling.
- Duplicate bookings.
- User and role management.
- Data import and export.
- Backup and restoration.
- Readiness and status calculations.

Check whether invalid state transitions are prevented at the data layer rather than only through UI controls.

### G. UI, responsiveness and accessibility

Inspect the application at viewport widths of:

- 320 px
- 360 px
- 390 px
- 768 px
- 1024 px
- 1440 px

Check:

- Horizontal overflow.
- Overlapping elements.
- Clipped text.
- Excessive whitespace.
- Inconsistent card heights.
- Broken layouts.
- Touch target sizes.
- Keyboard navigation.
- Focus management.
- Dialog behavior.
- Light and dark themes.
- Language-dependent text overflow.
- Missing accessibility labels.
- Loading, empty and error states.

Pay particular attention to the More page, Panchangam page, workspace connection and assistant onboarding.

### H. GitHub Pages deployment

Verify:

- Correct base URL configuration.
- Asset loading under `/vadhiyar-calendar/`.
- Direct navigation to application routes.
- Page refresh on nested routes.
- Service worker scope, if applicable.
- Cache versioning.
- Stale application assets after deployment.
- Production build behavior.
- Environment variable handling.
- Browser compatibility.
- Application behavior without a development server.

The production application must remain fully compatible with static hosting.

### I. Performance and resource usage

Inspect:

- Unnecessary React re-renders.
- Repeated Panchangam calculations.
- Excessive Google API calls.
- Repeated IndexedDB reads.
- Redundant synchronization.
- Large JavaScript bundles.
- Unnecessary blocking operations.
- Memory growth during extended use.
- Excessive network activity during idle periods.

Do not perform speculative optimizations. Establish evidence before changing working code.

## 6. Bug classification

Classify each confirmed issue:

| Severity | Definition |
|---|---|
| P0 | Security breach, data loss or critical application failure |
| P1 | Major functionality failure or incorrect calendar/business result |
| P2 | Recoverable functional, synchronization or compatibility defect |
| P3 | Minor UI, accessibility or usability defect |
| P4 | Maintainability or performance improvement without a confirmed functional defect |

Prioritize P0, P1 and P2.

Keep suspected issues separate from confirmed defects.

## 7. Repair methodology

For each confirmed bug:

1. Assign a unique bug ID.
2. Record the affected source files.
3. Describe the observed behavior.
4. Describe the expected behavior.
5. Establish reproducible steps or a failing test.
6. Identify the root cause.
7. Identify potentially affected functionality.
8. Implement the smallest robust fix.
9. Add or update regression tests.
10. Verify the fix.
11. Verify related functionality.
12. Record any remaining limitations.

Prefer fixing the underlying mechanism over adding special-case workarounds.

Do not suppress errors, weaken assertions, introduce arbitrary delays or catch exceptions silently to make tests pass.

## 8. Testing strategy

Use the existing test framework wherever possible.

Add appropriate tests for:

- Pure functions.
- Calendar boundary conditions.
- State transitions.
- Encryption and authorization.
- Mocked Google Drive responses.
- IndexedDB operations.
- Offline synchronization.
- React component behavior.
- End-to-end user workflows.

Use deterministic test data and synthetic accounts where possible.

If browser automation is available, use it to test actual application behavior.

Do not modify production Google Drive files or use real user data for destructive tests.

If an external integration cannot be tested, explicitly mark it UNVERIFIED.

## 9. Safety and change control

You may autonomously fix confirmed, localized defects.

Pause and request approval before:

- Changing the architecture.
- Changing the encryption format.
- Introducing an incompatible database migration.
- Changing traditional Panchangam calculation rules.
- Broadening OAuth permissions.
- Removing existing functionality.
- Performing destructive data operations.
- Making major dependency upgrades.
- Introducing new infrastructure.

Preserve all unrelated user changes.

Avoid large refactoring changes during the bug repair process.

## 10. Deliverables

Create or update the following documents under `docs/audit/`, unless the repository already defines a more appropriate location:

- `BUG_AUDIT.md` — confirmed and suspected issues, severity, evidence and status.
- `BUG_FIX_LOG.md` — root causes, implemented fixes and regression tests.
- `REGRESSION_TEST_MATRIX.md` — functionality, edge cases and verification results.
- `REMAINING_RISKS.md` — unresolved issues, external dependencies and verification blockers.

Keep these documents synchronized with the actual implementation.

## 11. Final verification

After implementing fixes:

- Run the production build.
- Run lint and type checks.
- Run all existing and newly added tests.
- Review the complete Git diff.
- Check for accidental changes.
- Check for exposed secrets.
- Verify GitHub Pages compatibility.
- Verify backward compatibility.
- Repeat the critical workflow tests.

Perform a second independent review of the changes. Look specifically for regressions introduced by the fixes themselves.

## 12. Final report

Provide a concise summary containing:

- Confirmed bugs by severity.
- Bugs fixed.
- Bugs remaining.
- Tests added.
- Tests passed and failed.
- Files modified.
- Security findings.
- Data compatibility findings.
- External integrations that remain unverified.
- Decisions requiring user approval.

Conclude with:

```text
Changed   | What was modified
Preserved | What remains unchanged
Verified  | What was actually tested
Remaining | Unresolved issues and blockers
```

Begin by inspecting the repository and establishing the baseline. Then proceed with the audit and repair. Do not merely propose a plan.

## 13. Persistent task ledger and execution tracking

Create and maintain:

`docs/audit/TASK_LEDGER.md`

The task ledger is the primary source of truth for the progress of the bug audit and repair activity. Maintain it throughout execution, not just at the end.

### 13.1 Ledger structure

Include the following sections:

1. Audit objectives and scope.
2. Architectural constraints.
3. Baseline repository state.
4. Progress dashboard.
5. Master task register.
6. Confirmed bug register.
7. Verification and regression status.
8. Decision log.
9. Blockers and dependencies.
10. Session history.
11. Next-session handoff.

### 13.2 Task identification

Use stable task IDs with the following prefixes:

| Prefix | Audit area |
|---|---|
| BASE | Baseline and repository inspection |
| SEC | Security and encryption |
| AUTH | Authentication and authorization |
| DRIVE | Google Drive integration |
| SYNC | Synchronization and offline operation |
| DATA | Data integrity and persistence |
| PAN | Panchangam calculations |
| SANK | Sankalpam generation |
| BIZ | Business logic |
| UI | User interface |
| A11Y | Accessibility |
| PERF | Performance |
| DEPLOY | GitHub Pages deployment |
| TEST | Testing and regression |
| DOC | Documentation |

Assign sequential IDs within each category, such as `SYNC-001` and `PAN-003`.

Never reuse or renumber existing task IDs.

### 13.3 Task lifecycle

Use these statuses:

- BACKLOG — Identified but not yet scheduled.
- READY — Dependencies satisfied.
- IN_PROGRESS — Currently being investigated or implemented.
- FIXED — Implementation completed but verification pending.
- VERIFIED — Acceptance criteria satisfied with recorded evidence.
- BLOCKED — Cannot proceed due to an identified dependency.
- DEFERRED — Intentionally postponed with documented justification.
- NOT_A_BUG — Investigation established that the reported behavior is correct.

A task is not complete merely because code has been modified.

### 13.4 Master task register

Maintain a table with the following columns:

| Task ID | Description | Priority | Status | Dependencies | Evidence |
|---|---|---|---|---|---|

For every nontrivial task, maintain a corresponding detailed record containing:

- Task ID and title.
- Objective.
- Affected functionality.
- Severity or priority.
- Current status.
- Dependencies.
- Source files and symbols.
- Observed behavior.
- Expected behavior.
- Reproduction steps.
- Root cause.
- Proposed fix.
- Implemented changes.
- Acceptance criteria.
- Regression tests.
- Verification evidence.
- Remaining risks.
- Last updated date.

For investigation tasks, explicitly distinguish confirmed defects from suspected defects.

### 13.5 Progress dashboard

Maintain counts for:

- Total tasks.
- Ready tasks.
- Tasks in progress.
- Fixed but unverified tasks.
- Verified tasks.
- Blocked tasks.
- Deferred tasks.
- Confirmed bugs by severity.
- Unresolved P0 and P1 bugs.
- Regression tests added.
- Tests passed and failed.

Calculate progress from the actual task register.

Report verified completion separately from implementation completion. Do not count blocked, deferred or unverified tasks as successfully completed.

### 13.6 Execution rules

1. Read the task ledger at the beginning of every session.
2. Reconcile the ledger with the actual repository state.
3. Identify the highest-priority ready task.
4. Mark it IN_PROGRESS before starting.
5. Record findings as the investigation progresses.
6. Create new tasks when additional defects are discovered.
7. Link related tasks and dependencies.
8. Mark a task FIXED after implementation.
9. Mark it VERIFIED only after acceptance criteria pass.
10. Update the dashboard after each meaningful state change.
11. Preserve completed task history.
12. Never silently delete unresolved tasks.
13. Do not repeat completed investigations unless new evidence warrants reopening them.
14. Continue with independent tasks when another task is blocked.

Limit simultaneous IN_PROGRESS tasks to three unless there is a documented reason.

### 13.7 Decision log

Record significant technical decisions using:

| Decision ID | Date | Decision | Rationale | Alternatives | Consequences | Approval |
|---|---|---|---|---|---|---|

Record architectural decisions, rejected alternatives and decisions requiring user approval.

Do not silently change previously agreed architectural constraints.

### 13.8 Verification evidence

For every VERIFIED task, record:

- Test command or reproduction procedure.
- Expected result.
- Actual result.
- Relevant test file.
- Verification date.
- Environment.
- Remaining limitations.

Distinguish:

- Automated verification.
- Manual verification.
- Mocked integration verification.
- Real external integration verification.

A mocked Google Drive test does not establish that real cross-account OAuth authorization works.

### 13.9 Session handoff

At the end of each session, update the following section:

**Current state**

- Completed tasks.
- Tasks currently in progress.
- Modified files.
- Latest build and test results.

**Next actions**

- Next three to five tasks in execution order.
- Required context.
- Dependencies.
- Known blockers.
- Decisions awaiting approval.

**Recovery instructions**

- How to reproduce the current application state.
- Commands needed to resume verification.
- Any incomplete changes requiring attention.

The next Codex session must be able to continue using the repository and task ledger alone, without requiring the previous conversation transcript.

### 13.10 Ledger consistency

Treat TASK_LEDGER.md as the master execution register.

Cross-reference BUG_AUDIT.md, BUG_FIX_LOG.md, REGRESSION_TEST_MATRIX.md and REMAINING_RISKS.md using stable task IDs.

Avoid duplicating detailed records unnecessarily. Use relative Markdown links where appropriate.

Before ending each session, verify that:

- Task IDs are unique.
- Status counts are consistent.
- Dependencies refer to valid tasks.
- Verified tasks contain evidence.
- Blocked tasks contain a reason.
- Completed fixes correspond to actual repository changes.
- No unresolved critical issue has been omitted.

Create the initial task ledger immediately after baseline repository inspection. Populate it with actionable tasks derived from the actual implementation, then maintain it continuously while performing the audit.
