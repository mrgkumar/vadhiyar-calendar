# Bug Fix Log

## PAN-001 — overnight transition geometry

- Changed `frontend/src/components/PanchangamOverview.tsx`.
- Added timestamp-preserving `localPoint`, `boundaryTimestamp`, and
  `timelineBoundaryPercent` flow.
- Added a regression asserting `2026-12-21T02:38` lands in the overnight
  portion of the `2026-12-20 06:30 → 2026-12-21 06:30` timeline.

## SANK-001 — solar month normalization

- Reused `solarMonthIndex` from `frontend/src/domain/panchangamVisualization.ts`.
- Sankalpam now maps Tamil-script and transliterated solar month labels to the
  same Rāśi and Ṛtu values.
- Added a regression asserting Tamil `மார்கழி` produces `தனுர்-மாஸே` and
  `ஹேமந்த-ருதௌ`.

## Verification

- Frontend: 35 files / 193 tests passed.
- Backend: 310 tests passed under the project Python 3.12 environment.
- Contract validator: passed with 46 requirements, 21 worksheets and 47 paths.
