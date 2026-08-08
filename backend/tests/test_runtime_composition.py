from app.api.clients import get_client_creation_service, get_client_read_service
from app.api.events import get_event_service
from app.config import Settings
from app.repositories.google_transactional import GoogleSheetsTransactionalRepository
from app.repositories.transactional import TransactionalInMemorySheetsRepository
from app.runtime import compose_google_calendar_processor, compose_google_repository, get_runtime_repository
from app.calendar.processor import CalendarQueueProcessor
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


def test_production_never_selects_in_memory_repository(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "local")
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None
    get_runtime_repository.cache_clear()


def test_google_runtime_does_not_fall_back_to_in_memory_repository(monkeypatch) -> None:
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "google")
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None
    get_runtime_repository.cache_clear()


def test_google_runtime_composes_explicit_adapter_without_memory_fallback(monkeypatch) -> None:
    expected = object()
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "google")
    monkeypatch.setenv("GOOGLE_MUTATIONS_ENABLED", "true")
    monkeypatch.setattr("app.runtime.Settings", lambda: type("ApprovedSettings", (), {"google_mutations_enabled": True})())
    monkeypatch.setattr("app.runtime.compose_google_repository", lambda settings: expected)
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is expected
    assert not isinstance(get_runtime_repository(), TransactionalInMemorySheetsRepository)
    get_runtime_repository.cache_clear()


def test_google_runtime_requires_explicit_mutation_approval(monkeypatch) -> None:
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "google")
    monkeypatch.delenv("GOOGLE_MUTATIONS_ENABLED", raising=False)
    monkeypatch.setattr("app.runtime.compose_google_repository", lambda _settings: (_ for _ in ()).throw(AssertionError("must remain gated")))
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None
    get_runtime_repository.cache_clear()


def test_google_runtime_fails_closed_when_configuration_or_adc_is_unavailable(monkeypatch) -> None:
    monkeypatch.setenv("VADHIYAR_RUNTIME_MODE", "google")
    monkeypatch.setattr("app.runtime.compose_google_repository", lambda settings: (_ for _ in ()).throw(RuntimeError("fictional ADC unavailable")))
    get_runtime_repository.cache_clear()
    assert get_runtime_repository() is None
    get_runtime_repository.cache_clear()


def test_google_repository_composition_is_explicit_and_injectable() -> None:
    class Service:
        def spreadsheets(self):
            raise AssertionError("fake composition must not call Google APIs")

    settings = Settings(
        google_oauth_client_id="fictional-client",
        operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar",
        panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="a-development-secret-long-enough",
    )
    repository = compose_google_repository(settings, sheets_service=Service())
    assert isinstance(repository, GoogleSheetsTransactionalRepository)
    assert repository.spreadsheet_id == "fictional-sheet"


def test_calendar_processor_composition_is_backend_only_and_injectable() -> None:
    class CalendarService:
        pass

    settings = Settings(
        google_oauth_client_id="fictional-client",
        operational_spreadsheet_id="fictional-sheet",
        calendar_id="fictional-calendar",
        panchangam_source_spreadsheet_id="fictional-panchangam",
        session_secret="a-development-secret-long-enough",
    )
    processor = compose_google_calendar_processor(
        settings,
        repository=TransactionalInMemorySheetsRepository(),
        calendar_service=CalendarService(),
    )
    assert isinstance(processor, CalendarQueueProcessor)
    assert processor.provider.calendar_id == "fictional-calendar"
