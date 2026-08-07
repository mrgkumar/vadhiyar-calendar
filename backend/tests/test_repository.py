from app.repositories.interfaces import InMemoryRepository


def test_domain_uses_repository_seam() -> None:
    repository = InMemoryRepository()
    repository.write_records("Clients", [{"ClientID": "fixture"}])
    assert repository.list_records("Clients")[0]["ClientID"] == "fixture"
