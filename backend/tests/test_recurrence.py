from datetime import date, time
from uuid import uuid4

from app.models.enums import OccurrenceSource, Paksha, RecurrenceMode, SeriesHealthStatus
from app.recurrence.service import EventSeriesDefinition, GeneratedOccurrence, PanchangamDate, RecurrenceGenerator
from app.services.series import SeriesService


def series(mode: RecurrenceMode, **kwargs) -> EventSeriesDefinition:
    return EventSeriesDefinition(series_id=uuid4(), recurrence_mode=mode, start_date=date(2026, 1, 1),
                                 default_start_time=time(6, 30), **kwargs)


def test_monthly_generation_is_idempotent_by_occurrence_key() -> None:
    definition = series(RecurrenceMode.GREGORIAN_MONTHLY_DAY, generation_horizon_date=date(2026, 4, 30), recurrence_config={"day": 15})
    generator = RecurrenceGenerator()
    first = generator.generate(definition)
    second = generator.generate(definition, existing=first.occurrences)
    assert [item.occurrence_key for item in first.occurrences] == [item.occurrence_key for item in second.occurrences]
    assert len(second.occurrences) == 4


def test_panchangam_matches_verified_source_only_and_reports_source_health() -> None:
    definition = series(RecurrenceMode.PANCHANGAM_TITHI, generation_horizon_date=date(2026, 12, 31),
                        recurrence_config={"masa": "SHRAVANA", "paksha": "KRISHNA", "tithi": "ASHTAMI"})
    rows = [PanchangamDate(gregorian_date=date(2026, 8, 8), timezone="Asia/Kolkata", masa="SHRAVANA",
                           paksha=Paksha.KRISHNA, tithi="ASHTAMI", source_label="Fictional fixture",
                           source_version="v1", verified=True)]
    result = RecurrenceGenerator().generate(definition, panchangam_dates=rows, system_horizon_date=date(2026, 12, 31))
    assert [item.local_date for item in result.occurrences] == [date(2026, 8, 8)]
    assert result.health_status is SeriesHealthStatus.WARNING
    assert result.source_coverage_end == date(2026, 8, 8)


def test_overridden_occurrence_survives_regeneration() -> None:
    definition = series(RecurrenceMode.GREGORIAN_ANNUAL_DATE, generation_horizon_date=date(2027, 12, 31),
                        recurrence_config={"month": 1, "day": 1})
    generated = RecurrenceGenerator().generate(definition).occurrences[0]
    overridden = generated.model_copy(update={"start_time": time(9), "occurrence_override": True,
                                               "occurrence_source": OccurrenceSource.SERIES_GENERATED})
    result = RecurrenceGenerator().generate(definition, existing=[overridden])
    assert result.occurrences[0].start_time == time(9)
    assert result.occurrences[0].occurrence_override is True


def test_string_false_panchangam_flags_are_not_treated_as_true() -> None:
    definition = series(RecurrenceMode.PANCHANGAM_AMAVASYA, generation_horizon_date=date(2026, 8, 31))
    rows = [SeriesService._panchangam({"GregorianDate": "2026-08-08", "Timezone": "Asia/Kolkata", "IsAmavasya": "TRUE",
        "SourceLabel": "Fictional fixture", "SourceVersion": "v1", "Verified": "FALSE", "RecordState": "ACTIVE"})]
    result = RecurrenceGenerator().generate(definition, panchangam_dates=rows, system_horizon_date=date(2026, 8, 31))
    assert result.occurrences == []
    assert result.health_status is SeriesHealthStatus.ERROR


def test_effective_horizon_is_returned_from_the_supplied_system_horizon() -> None:
    definition = series(RecurrenceMode.GREGORIAN_ANNUAL_DATE,
                        recurrence_config={"month": 1, "day": 1})
    result = RecurrenceGenerator().generate(definition, system_horizon_date=date(2027, 8, 8))
    assert result.effective_horizon_date == date(2027, 8, 8)
