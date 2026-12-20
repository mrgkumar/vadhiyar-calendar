# GitHub Pages deployment scaffold

The frontend will be built with Vite and deployed by GitHub Actions. Configure the repository Pages source as GitHub Actions and provide only public values (`VITE_GOOGLE_CLIENT_ID`, restricted `VITE_GOOGLE_PICKER_API_KEY`, `VITE_ENVIRONMENT`). Leave `VITE_API_ORIGIN` empty for the browser-only pilot. Never publish passphrases, tokens, private keys, ciphertext contents, or client data.

Live GitHub Pages deployment is VERIFIED at
https://mrgkumar.github.io/vadhiyar-calendar/ from commit `3112b9c`.
Google OAuth, Picker, and Drive integration remain NOT YET VERIFIED.

The discoverable workflow is `.github/workflows/pages.yml`; this directory
keeps the deployment reference copy. The repository CI workflow runs the credential-free frontend E2E shell suite
with Playwright. It does not require Google credentials or a deployed API.

The manual Pages workflow runs lint, TypeScript, unit tests, and the production
Vite build before uploading the artifact. It passes the configured Pages base
path to Vite and adds a static `404.html` SPA fallback for deep links. A
successful workflow still does not prove the deployed API or Google
integrations.
