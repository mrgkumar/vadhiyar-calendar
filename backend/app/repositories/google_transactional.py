from __future__ import annotations

import json
from copy import deepcopy
from typing import Any
from uuid import UUID

from app.repositories.google_sheets import GoogleSheetsRepository
from app.repositories.transactional import (IdempotencyConflict, MutationRequest, MutationResult,
                                             TransactionalInMemorySheetsRepository)


class GoogleSheetsTransactionalRepository(GoogleSheetsRepository):
    """Transactional Google Sheets adapter using one preflighted batchUpdate.

    All validation, idempotency, version checks, audit rows, and delta evidence
    are produced by the credential-free transactional model before the single
    Google mutation request is sent. The service identity is injected; this
    class never runs in browser code.
    """

    def apply(self, request: MutationRequest, *, now=None) -> MutationResult:
        return self.apply_batch([request], now=now)[0]

    def apply_batch(self, requests: list[MutationRequest], *, now=None) -> list[MutationResult]:
        if not requests:
            return []
        snapshot = self.workbook_snapshot()
        prior = self._prior_results(snapshot, requests)
        if prior:
            if len(prior) != len(requests):
                raise IdempotencyConflict("a batch cannot mix replayed and new request IDs")
            return prior
        preflight = TransactionalInMemorySheetsRepository(deepcopy(snapshot))
        results = preflight.apply_batch(requests, now=now)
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
