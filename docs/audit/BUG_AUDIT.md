# Bug Audit

Updated: 2026-12-20. See [`TASK_LEDGER.md`](./TASK_LEDGER.md) for the live
execution register.

## Confirmed defects

| ID | Severity | Defect | Root cause | Status |
|---|---:|---|---|---|
| PAN-001 | P1 | Overnight Yoga/Karaṇa transitions were plotted near the start of the selected day | Timeline geometry discarded the boundary date and retained only `HH:MM` | Fixed and verified |
| SANK-001 | P1 | Tamil-script solar month could fall back to the lunar month in Sankalpam | Rāśi lookup used only transliterated month keys | Fixed and verified |

## Confirmed maintainability finding

| ID | Severity | Finding | Status |
|---|---:|---|---|
| PERF-001 | P4 | Production build contains an 8.2 MB minified Vakya data chunk | The source is large, but Vite already emits it as a separate dynamic chunk | Deferred pending mobile profiling; not a confirmed functional defect |

## Suspected/unverified items

- Live Drive token expiry, revocation, and cross-account isolation require the
  two-account pilot smoke; mocked tests are not external proof.
- GitHub Pages direct-route refresh requires deployed-host verification.
- Accessibility and browser-specific SVG clipping need a fresh browser capture
  after this repair.
