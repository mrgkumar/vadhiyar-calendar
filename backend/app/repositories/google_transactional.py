from __future__ import annotations

import json
from threading import RLock
from copy import deepcopy
from typing import Any
from uuid import UUID

from app.repositories.google_sheets import GoogleSheetsRepository
from app.repositories.transactional import (IdempotencyConflict, MutationRequest, MutationResult,
                                             TransactionalInMemorySheetsRepository)


class GoogleWorkbookDriftError(RuntimeError):
    """The authoritative workbook changed during a mutation preflight."""


class GoogleSheetsTransactionalRepository(GoogleSheetsRepository):
    """Transactional Google Sheets adapter using one preflighted batchUpdate.

    All validation, idempotency, version checks, audit rows, and delta evidence
    are produced by the credential-free transactional model before the single
    Google mutation request is sent. The service identity is injected; this
    class never runs in browser code.
    """

    def __init__(self, spreadsheet_id: str, service, schema=None) -> None:
        super().__init__(spreadsheet_id, service, schema)
        # Cloud Run is configured with one worker and request concurrency one,
        # but keep the adapter safe if it is composed in a multi-threaded
        # process or reused by a local integration harness.
        self._mutation_lock = RLock()

    def apply(self, request: MutationRequest, *, now=None) -> MutationResult:
        return self.apply_batch([request], now=now)[0]

    def list_changes(self, after_sequence: int = 0) -> list[dict[str, Any]]:
        """Read deltas from the authoritative SyncChanges worksheet."""
        return sorted(
            (row for row in self.list_rows("SyncChanges") if int(row["ChangeSeq"]) > after_sequence),
            key=lambda row: int(row["ChangeSeq"]),
        )

    def get_row(self, sheet: str, entity_id: UUID) -> dict[str, Any] | None:
        """Read one authoritative row without exposing worksheet coordinates."""
        id_column = TransactionalInMemorySheetsRepository.ID_COLUMNS.get(sheet)
        if not id_column:
            raise ValueError(f"mutation identity is not configured for {sheet}")
        for row in self.list_rows(sheet):
            if str(row.get(id_column)) == str(entity_id):
                return dict(row)
        return None

    def get_processed(self, request_id: UUID) -> MutationResult | None:
        """Return a previously accepted mutation for idempotent replay."""
        snapshot = self.workbook_snapshot()
        row = next(
            (item for item in snapshot["ProcessedRequests"]["rows"]
             if str(item.get("RequestID")) == str(request_id)),
            None,
        )
        if row is None:
            return None
        try:
            return MutationResult.model_validate_json(str(row["ResultJSON"]))
        except (KeyError, ValueError, json.JSONDecodeError) as error:
            raise IdempotencyConflict("stored idempotency result is malformed") from error

    def apply_batch(self, requests: list[MutationRequest], *, now=None) -> list[MutationResult]:
        if not requests:
            return []
        with self._mutation_lock:
            snapshot = self.workbook_snapshot()
            prior = self._prior_results(snapshot, requests)
            if prior:
                if len(prior) != len(requests):
                    raise IdempotencyConflict("a batch cannot mix replayed and new request IDs")
                return prior
            preflight = TransactionalInMemorySheetsRepository(deepcopy(snapshot), schema=self.schema)
            results = preflight.apply_batch(requests, now=now)
            # The in-memory transaction enforces row-level invariants; run the
            # workbook-level gate before any Google mutation is submitted.
            preflight.schema.validate_workbook(preflight._workbook)

            # Sheets has no arbitrary-row compare-and-swap. Re-read the exact
            # preflight input immediately before composing the write so an
            # unsupported external edit fails closed instead of being silently
            # overwritten. This narrows, but does not eliminate, the TOCTOU
            # window; the Cloud Run serialization gate remains mandatory.
            current = self.workbook_snapshot()
            if current != snapshot:
                raise GoogleWorkbookDriftError(
                    "authoritative workbook changed during mutation preflight; retry after review"
                )
            sheet_ids = self.sheet_ids()
            body = {"requests": self._diff_requests(snapshot, preflight._workbook, sheet_ids)}
            if body["requests"]:
                self.service.spreadsheets().batchUpdate(
                    spreadsheetId=self.spreadsheet_id, body=body,
                ).execute()
            return results

    @staticmethod
    def _prior_results(snapshot: dict[str, dict[str, Any]], requests: list[MutationRequest]) -> list[MutationResult]:
        rows = {str(row.get("RequestID")): row for row in snapshot["ProcessedRequests"]["rows"]}
        found: list[MutationResult] = []
        for request in requests:
            row = rows.get(str(request.request_id))
            if row is None:
                continue
            stored_fingerprint = str(row.get("RequestFingerprint", "")).strip()
            if not stored_fingerprint:
                raise IdempotencyConflict("stored idempotency fingerprint is missing")
            if stored_fingerprint != TransactionalInMemorySheetsRepository._fingerprint(request):
                raise IdempotencyConflict("RequestID was already used for a different mutation")
            try:
                result = MutationResult.model_validate_json(str(row["ResultJSON"]))
            except (KeyError, ValueError, json.JSONDecodeError) as error:
                raise IdempotencyConflict("stored idempotency result is malformed") from error
            found.append(result.model_copy(update={"replayed": True}))
        return found

    @staticmethod
    def _diff_requests(before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]], sheet_ids: dict[str, int]) -> list[dict[str, Any]]:
        requests: list[dict[str, Any]] = []
        for sheet_name, table in after.items():
            sheet_id = sheet_ids[sheet_name]
            old_rows = before[sheet_name]["rows"]
            new_rows = table["rows"]
            columns = table["columns"]
            for index, row in enumerate(new_rows[:len(old_rows)]):
                if row != old_rows[index]:
                    requests.append({"updateCells": {"start": {"sheetId": sheet_id, "rowIndex": index + 1, "columnIndex": 0},
                        "rows": [{"values": [_cell(row[column]) for column in columns]}], "fields": "userEnteredValue"}})
            appended = new_rows[len(old_rows):]
            if appended:
                requests.append({"appendCells": {"sheetId": sheet_id, "rows": [{"values": [_cell(row[column]) for column in columns]} for row in appended], "fields": "userEnteredValue"}})
        return requests


def _cell(value: Any) -> dict[str, Any]:
    if isinstance(value, (dict, list)):
        value = json.dumps(value, separators=(",", ":"), sort_keys=True)
    elif value is None:
        value = ""
    elif isinstance(value, bool):
        value = "TRUE" if value else "FALSE"
    return {"userEnteredValue": {"stringValue": str(value)}}
