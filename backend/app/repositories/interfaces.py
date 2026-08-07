from collections.abc import Mapping
from typing import Protocol


class OperationalRepository(Protocol):
    """Domain-facing persistence seam; worksheet coordinates stay behind implementations."""

    def list_records(self, entity_type: str) -> list[Mapping[str, object]]: ...

    def write_records(self, entity_type: str, records: list[Mapping[str, object]]) -> None: ...


class InMemoryRepository:
    def __init__(self) -> None:
        self._records: dict[str, list[Mapping[str, object]]] = {}

    def list_records(self, entity_type: str) -> list[Mapping[str, object]]:
        return list(self._records.get(entity_type, []))

    def write_records(self, entity_type: str, records: list[Mapping[str, object]]) -> None:
        self._records[entity_type] = list(records)
