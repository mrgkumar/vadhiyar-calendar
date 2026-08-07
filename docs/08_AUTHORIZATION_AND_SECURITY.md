# Authorization and Security

## Security goals

No Sheets/Drive/Calendar scopes for ordinary users; no service credentials in frontend; server-side authorization for every protected request; minimum assistant disclosure; safe cache partition/revocation; CSRF/origin protection; auditable writes.

## Identity flow

```mermaid
sequenceDiagram
    participant U as Browser
    participant G as Google Identity Services
    participant A as Cloud Run API
    participant S as Users Sheet
    U->>G: Google sign-in
    G-->>U: ID credential
    U->>A: POST /auth/exchange
    A->>A: Verify signature, issuer, audience, expiry
    A->>S: Lookup verified GoogleSubject
    S-->>A: Active user + role
    A-->>U: Secure HttpOnly app session + CSRF mechanism
```

Use Google `sub`, not email, as immutable identity key.

## Session and CSRF

Production cookie: Secure, HttpOnly, bounded lifetime, appropriate SameSite for same-site custom subdomains. Mutations require CSRF token and Origin validation. Credentialed CORS uses explicit allowed app origin; never wildcard.

Do not store a long-lived bearer session token in localStorage.

## Role authorization

### ADMIN
May manage clients, colleagues/users, master data, events, assignments, tasks, operational risks, recurrence/Panchangam imports, intake promotion and Calendar retries.

### ASSISTANT
May receive only own colleague identity, own assignments, assigned events, minimum relevant client/contact/location, AssistantVisibleNotes, own relevant tasks and assignment-relevant warning explanations. May update only permitted own assignment/task fields.

Must not receive InternalNotes, unrelated clients/events, raw intake payloads, broad audit history or admin configuration.

## Sync projection security

Authorization is enforced before payload creation. `SyncChanges.PayloadJSON` for an assistant audience must already be minimized; never write an admin payload and rely on frontend filtering.

## Cache privacy

IndexedDB name includes environment + GoogleSubject + DatasetGeneration. On logout/account switch stop sync/outbox, close account database and clear sensitive memory. A `REVOKE` delta removes summary/detail in the same atomic local transaction.

## Service identity/secrets

Use a dedicated least-privilege Cloud Run service account shared only to required operational/Panchangam Sheets, Calendar and Secret Manager secrets. No service-account JSON committed to repository or frontend.

## Input/content security

Validate lengths, enums, UUIDs, versions, URLs and phone normalization. Treat notes/Form payload as untrusted text; do not render arbitrary HTML. Rate-limit sensitive/import endpoints as practical.

## Browser security headers

HTTPS, CSP, Referrer-Policy, X-Content-Type-Options and frame-ancestor protection. No third-party analytics/tracking by default.

## Audit

Every accepted authoritative mutation records actor, action, entity, before/after where appropriate, RequestID/source and timestamp without unnecessarily logging sensitive note contents.

## Release gate

No production release with mock auth, wildcard credentialed CORS, frontend private credentials, browser-direct Sheets, assistant over-disclosure, or mutation paths missing CSRF/idempotency/version policy.
