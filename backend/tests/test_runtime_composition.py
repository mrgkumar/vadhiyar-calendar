from app.api.clients import get_client_creation_service, get_client_read_service
from app.api.events import get_event_service
from app.runtime import get_runtime_repository
from app.services.clients import ClientCreationService, ClientReadService
from app.services.events import EventService


def test_local_runtime_composes_shared_credential_free_repository(monkeypatch) -> None:
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "local")
    get_runtime_repository.cache_clear()
    creation = get_client_creation_service()
    reading = get_client_read_service()
    events = get_event_service()
    assert isinstance(creation, ClientCreationService)
    assert isinstance(reading, ClientReadService)
    assert isinstance(events, EventService)
    assert creation.repository is reading.repository is events.repository is get_runtime_repository()
    get_runtime_repository.cache_clear()


def test_runtime_is_unavailable_without_explicit_local_mode(monkeypatch) -> None:
    monkeypatch.delenv("VADHIYAR_RUNTIME_MODE", raising=False)
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None


def test_google_runtime_does_not_fall_back_to_in_memory_repository(monkeypatch) -> None:
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "google")
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None
    get_runtime_repository.cache_clear()
