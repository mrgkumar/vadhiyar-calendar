# GitHub Pages deployment scaffold

The frontend will be built with Vite and deployed by GitHub Actions. Configure the repository Pages source as GitHub Actions and provide only public values (`VITE_API_ORIGIN`, `VITE_GOOGLE_CLIENT_ID`, `VITE_ENVIRONMENT`) to the frontend build.

Live GitHub Pages deployment is Phase 0B and remains NOT YET VERIFIED.

The repository CI workflow runs the credential-free frontend E2E shell suite
with Playwright. It does not require Google credentials or a deployed API.
