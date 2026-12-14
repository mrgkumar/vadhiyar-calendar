# Browser Pilot Live Acceptance — 2026-12-14

Status: NOT RUN — requires the owner’s deployed-origin two-account session.

This record intentionally excludes email addresses, tokens, passphrases, file
IDs, private keys, and client/family data. Use role labels only.

## Candidate

| Field | Value |
| --- | --- |
| Git commit | `6048f9d` plus uncommitted cache-lock slice; commit pending writable Git metadata |
| Deployed origin | NOT PROVIDED |
| Browser/device | NOT RUN |
| Admin role | NOT RUN |
| Assistant role | NOT RUN |

## Acceptance matrix

| Check | Result | Evidence/notes |
| --- | --- | --- |
| Admin GIS sign-in | NOT RUN | |
| Assistant GIS sign-in | NOT RUN | |
| Master accessible only to admin | NOT RUN | |
| Projection readable by named assistant | NOT RUN | |
| Assistant cannot read master | NOT RUN | |
| Assistant can write only request channel | NOT RUN | |
| Offline request queues locally | NOT RUN | |
| Reconnect uploads one request | NOT RUN | |
| Admin approves request | NOT RUN | |
| Projection refresh reaches assistant | NOT RUN | |
| Same request ID is idempotent | NOT RUN | |
| Stale version is reported as STALE | NOT RUN | |
| Wrong passphrase is denied | NOT RUN | |
| Expired/revoked projection is denied | NOT RUN | |
| Residual offline-data limitation explained | NOT RUN | |

## Go/no-go

Decision: NOT DECIDED.

The pilot must not be called operationally ready until the ACL, request,
replay, expiry/revocation, and offline limitation rows have evidence.
