# Remaining Risks

## External verification blockers

- Real Google Drive authorization, expiry, revocation and assistant projection
  isolation are not established by local tests.
- The current public GitHub Pages deployment serves the base-path assets and
  SPA fallback document, but the latest uncommitted source changes have not
  been deployed.
- Playwright's bundled Chromium is not usable in this managed environment;
  local Chrome is now the verified browser path for local E2E.

## Product risks

- The Vakya dataset is large (7.9 MB JS, approximately 450 KB gzip) but already
  dynamically split. Optimize only after representative mobile profiling.
- Source rows marked incomplete or unverified must remain visibly so; the UI
  must not imply religious or external-source verification that has not occurred.
- The legacy `DayTimeline` implementation remains in the source as an unused
  comparison reference and should be removed after the SVG renderer review is
  complete, with a focused diff and regression run.

## Environment risk

Use the repository `.venv` (Python 3.12) for backend validation. The shell's
default Python is 3.8 and produces misleading collection failures for this
project.
