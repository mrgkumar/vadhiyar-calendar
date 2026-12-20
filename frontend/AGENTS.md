# Frontend guidance

- Keep the UI mobile-first and accessible with the existing custom blue-first
  visual system; avoid adding a large component framework.
- Use typed domain records and the Dexie cache for normal reads.
- Local demo mode is selected only when `VITE_API_ORIGIN` is absent. Keep demo
  seed data clearly separate from authenticated production/bootstrap data.
- Do not place Google credentials, secrets, master data, or passwords in the
  bundle or localStorage.
- Keep role projections explicit: assistants receive only authorized records.
- Run `npm run lint`, `npm run typecheck`, `npm test -- --run`, and
  `npm run build` after meaningful frontend changes.
- For browser E2E in this managed environment, Playwright's bundled Chromium
  may exit with `SIGTRAP`. Use the installed system browser instead:
  `npm run test:e2e:local-chrome` (it sets
  `PLAYWRIGHT_EXECUTABLE_PATH=/usr/bin/google-chrome`). This launches a clean
  Playwright context; it does not use the user's logged-in Chrome profile or
  ChatGPT extension state.
