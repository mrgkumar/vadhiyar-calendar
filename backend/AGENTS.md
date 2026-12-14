# Backend guidance

- Keep API, service/domain, and repository layers separate. Endpoint handlers
  must not address worksheet coordinates directly.
- Google Sheets remains the authoritative operational store; Calendar is only a
  projection. Service identity credentials stay outside the repository.
- Validate optimistic versions, idempotency keys, authorization projections,
  audit records, and CSRF/session rules at the boundary.
- Vakya Panchangam is the configured source pipeline. Import normalized rows
  through preview and explicit approval; never calculate or fabricate dates in
  the API.
- Run `python -m pytest -q` and `python scripts/validate_contracts.py` after
  meaningful backend or contract changes.
