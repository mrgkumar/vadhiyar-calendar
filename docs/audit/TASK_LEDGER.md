# Vadhiyar Calendar Audit Task Ledger

Updated: 2026-12-20

This is the live execution register for the audit and repair work described by
[`task_ledger.md`](./task_ledger.md). It records verified repository evidence;
it does not treat code changes or mocked Google tests as external integration
proof.

## 1. Scope and constraints

The audit covers application correctness, Vākya Pañcāṅgam presentation and
boundaries, Sankalpam terminology, Google/Drive pilot seams, IndexedDB/offline
behavior, security, accessibility, GitHub Pages compatibility and performance.
The application remains static-host compatible, client-encrypted for the
serverless pilot, local-first, and free of additional backend infrastructure.

## 2. Baseline repository state

- Branch: `main`.
- Existing user changes were preserved; this session began with Panchangam
  visualization files and `temp/` untracked.
- Frontend: React + TypeScript + Vite, 35 test files.
- Backend: FastAPI/Pydantic code and 310 passing Python tests when run with the
  repository Python 3.12 virtual environment.
- System `python` is Python 3.8 and cannot run this Python 3.12 project. The
  canonical backend command is `PYTHONPATH=backend:. .venv/bin/python -m pytest -q`.
- No real Google credentials, workbook mutation, Calendar mutation, or deploy
  was performed during this session.

## 3. Progress dashboard

| Metric | Count |
|---|---:|
| Total tasks | 14 |
| Ready | 0 |
| In progress | 0 |
| Fixed, unverified | 0 |
| Verified | 12 |
| Blocked | 1 |
| Deferred | 1 |
| Confirmed P0/P1 bugs unresolved | 0 |
| Confirmed P2 bugs unresolved | 0 |
| Confirmed P4 findings unresolved | 1 |
| Regression tests added this session | 3 |

## 4. Master task register

| Task ID | Description | Priority | Status | Dependencies | Evidence |
|---|---|---:|---|---|---|
| BASE-001 | Reconcile worktree, entry points, dependencies and current changes | P2 | VERIFIED | — | `git status`, source tree, package manifests, 2026-12-20 session |
| BASE-002 | Establish frontend/backend/contract baseline | P1 | VERIFIED | BASE-001 | lint, typecheck, build, 193 frontend tests, 310 backend tests, contract validator |
| PAN-001 | Preserve next-day transition date when plotting sunrise-day timeline | P1 | VERIFIED | BASE-002 | `timelineBoundaryPercent` regression; next-day 02:38 plots at 80–90% |
| PAN-002 | Normalize solar month aliases for Kāla Cakra | P1 | VERIFIED | BASE-002 | Mārgaḻi/மார்கழி resolve to wheel index 8; existing visualization tests |
| SANK-001 | Use normalized solar month for Rāśi and Ṛtu in Sankalpam | P1 | VERIFIED | PAN-002 | Tamil-script month regression; `தனுர்-மாஸே`, `ஹேமந்த-ருதௌ` asserted |
| TEST-001 | Add boundary and terminology regressions | P2 | VERIFIED | PAN-001,SANK-001 | `PanchangamOverview.test.ts`; 193 frontend tests pass |
| SEC-001 | Scan repository for accidental credentials and sensitive artifacts | P0 | VERIFIED | BASE-001 | targeted repository scan found only test/demo token literals; no credential material |
| UI-001 | Recheck mobile overflow and SVG/text clipping after visualization changes | P2 | VERIFIED | BASE-002 | `panchangam-visualization.spec.ts`; local Chrome E2E 12/12 passed at 320/390/430/1440 px |
| DEPLOY-001 | Verify GitHub Pages base path and direct-route refresh behavior | P1 | VERIFIED | BASE-002 | base-path build, asset audit, deployed assets HTTP 200, `/panchangam` serves SPA fallback body |
| PERF-001 | Measure and decide whether the Vakya data chunk needs further optimization | P4 | DEFERRED | BASE-002 | Already dynamically split: 7.9 MB JS / about 450 KB gzip; no safe reduction selected without profiling |
| DRIVE-001 | Re-verify two-account Drive authorization and revocation against live pilot | P1 | BLOCKED | external Google accounts | Requires user-assisted live smoke; no destructive operations allowed |
| MORE-001 | Redesign More as a compact, grouped control centre without changing business logic | P2 | VERIFIED | browser visual review | Grouped control-centre layout, truthful cache-state labels and full-width desktop admin sections; local Google Chrome review at 390px and 1440px showed no horizontal overflow; frontend checks pass |
| UI-002 | Extend visual audit across primary and detail routes | P2 | VERIFIED | BASE-002 | Installed Google Chrome checked primary routes at 320/390/768/1440px and detail routes at 390/1440px; no horizontal overflow or page errors; tightened first-load cache loading spacing |
| CLEAN-001 | Remove unused pre-SVG DayTimeline comparison implementation and add route-refresh/accessibility smoke coverage | P2 | VERIFIED | UI-002 | Removed dead component and unused Gantt CSS; local Chrome E2E 19/19 passed, including six primary routes at 390px with reload and overflow assertions |

## 5. Confirmed bug register

### PAN-001 — next-day transitions plotted as same-day

- Severity: P1. A boundary such as `2026-12-21T02:38` was reduced to `02:38`
  and plotted against the selected date.
- Fix: timeline rendering now retains the timestamp date through
  `timelineBoundaryPercent`; labels still show local `HH:MM`.
- Risk: source rows with malformed timestamps remain intentionally unplotted
  rather than being guessed.

### SANK-001 — Tamil solar month fell back to lunar month

- Severity: P1. `மார்கழி` was not recognized by the Sankalpam Rāśi lookup,
  producing `மார்கஶீர்ஷ-மாஸே` instead of `தனுர்-மாஸே`.
- Fix: the canonical solar-month alias helper is used for Sankalpam and the
  Rāśi is selected by normalized month index.

## 6. Verification and regression status

| Check | Result |
|---|---|
| `npm run lint` | PASS |
| `npm run typecheck` | PASS |
| `npm run test` | PASS — 35 files, 193 tests |
| `npm run build` | PASS — existing large-chunk warning remains |
| `PYTHONPATH=backend:. .venv/bin/python -m pytest -q` | PASS — 310 tests |
| `PYTHONPATH=backend .venv/bin/python scripts/validate_contracts.py` | PASS — 46 requirements, 21 worksheets, 47 paths |
| System-Python backend command | NOT VALID — system Python 3.8; use `.venv/bin/python` |
| Real Google Drive/Calendar smoke | UNVERIFIED this session |
| GitHub Pages deployed-host smoke | UNVERIFIED this session |

## 7. Decision log

| Decision ID | Date | Decision | Rationale | Alternatives | Consequences | Approval |
|---|---|---|---|---|---|---|
| AUDIT-001 | 2026-12-20 | Keep source timestamps through timeline geometry | Sunrise-day rendering must distinguish same-day and overnight transitions | Guess from `HH:MM`; rejected | Malformed timestamps render as unavailable | Engineering repair |
| AUDIT-002 | 2026-12-20 | Reuse canonical month aliases in Sankalpam and wheels | Prevent religious terminology drift between views | Duplicate lookup tables; rejected | One shared normalization seam | Engineering repair |
| AUDIT-003 | 2026-12-20 | Keep More as navigation and status surface; do not embed full Panchangam | Avoid duplicate heavy UI/state and preserve one authoritative Panchangam route | Embedded overview; rejected | More page is lighter and the full Panchangam remains at `/panchangam` | Engineering repair |

## 8. Blockers and dependencies

- Live two-account Drive authorization/revocation requires the user’s browser
  and Google test accounts; it is not proven by unit tests.
- GitHub Pages smoke needs a deployed candidate and must not be inferred from a
  local Vite server. The current public deployment's root assets and fallback
  document were checked; this session did not deploy the new source changes.
- Playwright's bundled Chromium exits with SIGTRAP in this environment; local
  Chrome is available as an alternative executable.
- Performance work needs a measured loading profile before changing data
  packaging.
- PERF-001 was measured: the large source is already a separate lazy chunk;
  further optimization is deferred until mobile loading data justifies a
  format change.
- MORE-001 was reviewed with installed Google Chrome under Xvfb at 390px and
  1440px. No horizontal overflow was observed. This verifies local fixture-mode
  rendering only; it does not verify live Google integration.
- UI-002 was reviewed with installed Google Chrome across Home, Today, This
  Week, Clients, Panchangam, More, ceremony detail, task detail and intake
  detail routes. No horizontal overflow or page errors were observed at the
  tested widths.
- CLEAN-001 removed the unused pre-SVG timeline implementation and its CSS;
  the active `ReferenceDayTimeline` remains the single timeline renderer.
  Added a primary-route reload/overflow smoke and corrected an ambiguous pilot
  E2E locator exposed by the More-page daily-tool shortcut. Local Chrome E2E:
  19/19 passed.

## 9. Session history

### 2026-12-20

- Read the audit execution specification and reconciled it with the actual
  repository.
- Established baseline: frontend checks passed; backend passed only under the
  project Python 3.12 environment; contracts passed.
- Fixed PAN-001 and SANK-001; added two regressions.
- Attempted local Chromium smoke; environment blocked browser launch, recorded
  as UI-001. Found `/usr/bin/google-chrome`; configured an opt-in local Chrome
  launch path, then verified the Panchangam smoke with it.
- Redesigned More into a control-centre layout, removed the embedded Panchangam
  from More, added feature mapping documentation, added responsive E2E coverage,
  and corrected desktop full-width administration/data-management layout.
- Reviewed `/more` in installed Google Chrome at 390px and 1440px; both widths
  fit without horizontal overflow.
- Extended the Chrome audit to primary and detail routes at mobile and desktop
  widths; tightened `.workspace-loading` spacing to remove excessive first-load
  blank space across all pages.
- Updated this ledger and audit deliverables.

## 10. Next-session handoff

1. Schedule the user-assisted two-account Drive revocation smoke.
2. Deploy this reviewed source only after explicit approval, then repeat the
   deployed-host smoke against the new candidate.

Recovery:

```bash
cd /home/ganesh/Documents/Research/vadhiyar_calendar
npm --prefix frontend run test
PYTHONPATH=backend:. .venv/bin/python -m pytest -q
PYTHONPATH=backend .venv/bin/python scripts/validate_contracts.py
```
