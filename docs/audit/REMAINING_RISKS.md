# Remaining Risks

## External verification blockers

- Real Google Drive authorization, expiry, revocation and assistant projection
  isolation are not established by local tests.
- The current public GitHub Pages deployment serves the base-path assets and
  SPA fallback document. The latest local cleanup changes are not yet deployed.
- Playwright's bundled Chromium is not usable in this managed environment;
  local Chrome is now the verified browser path for local E2E.

## Product risks

- The Vakya dataset is large (7.9 MB JS, approximately 450 KB gzip) but already
  dynamically split. Optimize only after representative mobile profiling.
- Source rows marked incomplete or unverified must remain visibly so; the UI
  must not imply religious or external-source verification that has not occurred.
- The legacy pre-SVG `DayTimeline` implementation was removed after the SVG
  renderer review, with a focused diff and regression run. The active
  `ReferenceDayTimeline` is now the only timeline renderer.

## Environment risk

Use the repository `.venv` (Python 3.12) for backend validation. The shell's
default Python is 3.8 and produces misleading collection failures for this
project.
