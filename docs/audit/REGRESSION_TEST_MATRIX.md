# Regression Test Matrix

| Area | Case | Test/evidence | Result |
|---|---|---|---|
| Sankalpam | Sunday uses `பானு வாஸர` and traditional Sanskrit-derived terms | `PanchangamOverview.test.ts` | PASS |
| Sankalpam | Tamil solar month maps to Rāśi and season | `PanchangamOverview.test.ts` | PASS |
| Timeline | Next-day boundary retains its date | `timelineBoundaryPercent` regression | PASS |
| Contracts | 46 FR IDs, 21 worksheets, enum parity, route parity | `scripts/validate_contracts.py` | PASS |
| Frontend | Full component/domain/sync/auth suite | `npm run test` | PASS — 193 |
| Backend | Domain/API/repository suite | `.venv/bin/python -m pytest -q` | PASS — 310 |
| Build | Production static bundle | `npm run build` | PASS; size warning |
| Mobile layout | 320/390/430/1440 widths | `panchangam-visualization.spec.ts` using `/usr/bin/google-chrome` | PASS |
| External Drive | two-account auth and revocation | live browser smoke required | UNVERIFIED |
| GitHub Pages | base path, asset loading and nested fallback document | local base-path build + deployed HTTP smoke | PASS; current source is not deployed |
