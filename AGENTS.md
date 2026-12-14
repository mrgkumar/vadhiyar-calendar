# Vadhiyar Calendar engineering guidance

## Product boundary

This repository implements the Vadhiyar Calendar / Purohit Coordination Hub.
The browser is a React + TypeScript + Vite client. Production data is accessed
through the approved serverless pilot flow or the FastAPI boundary; the browser
must never receive Google service credentials or read the operational workbook
directly.

## Local development

When `VITE_API_ORIGIN` is absent, the frontend runs in explicit local demo mode.
It seeds IndexedDB with demo records so cache-first routes can be reviewed
without Google credentials. Demo records are not production data and must never
be used to imply that a Google integration has been verified.

When `VITE_API_ORIGIN` is configured, the browser must use the authenticated
session and authorized cache. Do not silently fall back to demo data.

## Domain invariants

- Lifecycle, client confirmation, assistant coverage, readiness, tasks,
  operational risks, and Calendar state remain separate dimensions.
- `VERSION_CONFLICT` is technical optimistic-concurrency failure; operational
  risks are domain records with reason codes and suggested actions.
- Panchangam dates are curated Vakya source data imported through validation,
  preview, provenance, and explicit approval. The browser does not calculate
  astronomy or invent dates.
- Suggestions never mutate authoritative state automatically.
- Google Calendar is a projection, never the operational source of truth.

## Change discipline

Keep contracts, models, validators, tests, and docs synchronized. Prefer small
coherent changes, run the relevant checks, and do not claim external setup is
working without reproducible smoke evidence. Preserve IndexedDB cache-first
reads, cursor deltas, the mutation outbox, idempotency, versions, audit data,
and least-privilege projections.
