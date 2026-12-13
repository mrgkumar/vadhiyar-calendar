# Browser-only pilot design

Status: accepted for the browser-only pilot. See ADR 27 for the authorization
decision and its limits.

## Scope

Run a fictional two-account pilot with Today, This Week, assignment confirmation, and offline retry. The static React build runs without FastAPI or Cloud Run. GitHub Pages publishes app assets and public OAuth configuration only. Keep workspace identifiers, ceremony data, tokens, passwords, and key material out of the published build and repository.

## Storage approach

Use private Drive files with named-account permissions. Use one admin-controlled encrypted master, one read-only encrypted projection per assistant, and a separate request file per assistant with write access limited to that assistant and the admin. Verify this permission topology with real accounts before relying on it.

A shared editable encrypted master would give participants too much access. Manual file exchange could test the approval workflow but would leave Drive permissions and synchronization untested.

## Workflow

1. The admin signs in and connects a private pilot workspace at runtime. Use file-level OAuth access where the two-account setup supports it.
2. The admin publishes an authenticated encrypted projection containing only the assistant's assigned ceremonies and the fields needed to act. Each assistant receives a separate projection key. The master key stays with the admin. Digital signatures are deferred from this pilot.
3. The assistant reads the local encrypted cache after unlocking it. Confirming an assignment creates an encrypted outbox entry. The UI distinguishes queued, submitted, approved, rejected, and stale requests.
4. The admin opens the app and reviews each request. Check the workspace, member, assignment, expected version, request type and request ID against current master state. Record accepted request IDs alongside the authoritative edit to prevent retries from applying twice.
5. Republish the projection after approval. A failed publish remains retryable independently of the approved master edit.

Use one active admin device for authoritative writes during the pilot. Test interruptions and retries before expanding to multiple admins. Revocation removes future Drive access. Previously downloaded data can remain on a user's device.

## Verification

Use locally simulated storage to test offline replay, duplicate requests, stale versions, and rejected updates. Live acceptance requires verifying least-privilege OAuth, named-account sharing, assistant denial on master reads and projection writes, and the full approval loop on two accounts. Use fictional data throughout. Keep Calendar and operational migration outside this pilot.
