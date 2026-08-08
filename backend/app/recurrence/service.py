from __future__ import annotations

from datetime import date, time, timedelta
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.models.enums import OccurrenceSource, Paksha, RecurrenceMode, RecordState, SeriesHealthStatus


class PanchangamDate(BaseModel):
    gregorian_date: date
    timezone: str
    masa: str | None = None
    paksha: Paksha | None = None
    tithi: str | None = None
    nakshatra: str | None = None
    is_amavasya: bool = False
    source_label: str
    source_version: str
    verified: bool = False
    record_state: RecordState = RecordState.ACTIVE


class EventSeriesDefinition(BaseModel):
    series_id: UUID
    recurrence_mode: RecurrenceMode
    recurrence_config: dict[str, Any] = Field(default_factory=dict)
    start_date: date
    end_date: date | None = None
    generation_horizon_date: date | None = None
    default_start_time: time
    series_version: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def validate_dates(self) -> "EventSeriesDefinition":
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("series end date must not precede start date")
        if self.generation_horizon_date and self.generation_horizon_date < self.start_date:
            raise ValueError("generation horizon must not precede start date")
        if self.recurrence_mode is RecurrenceMode.CUSTOM_INTERVAL:
            interval = self.recurrence_config.get("intervalDays")
            if not isinstance(interval, int) or interval < 1:
                raise ValueError("CUSTOM_INTERVAL requires positive intervalDays")
        return self


class GeneratedOccurrence(BaseModel):
    occurrence_key: str
    local_date: date
    start_time: time
    occurrence_source: OccurrenceSource = OccurrenceSource.SERIES_GENERATED
    generated_from_series_version: int
    occurrence_override: bool = False


class SeriesGenerationResult(BaseModel):
    occurrences: list[GeneratedOccurrence]
    health_status: SeriesHealthStatus
    health_reason: str
    source_coverage_end: date | None = None
    effective_horizon_date: date | None = None


class RecurrenceGenerator:
    """Generate dates only from explicit Gregorian rules or verified source rows."""

    def generate(
        self,
        series: EventSeriesDefinition,
        *,
        panchangam_dates: list[PanchangamDate] = (),
        existing: list[GeneratedOccurrence] = (),
        system_horizon_date: date | None = None,
    ) -> SeriesGenerationResult:
        target_end = min((value for value in (series.end_date, series.generation_horizon_date, system_horizon_date) if value), default=None)
        if target_end is None:
            target_end = series.start_date + timedelta(days=365)
        source_by_date: dict[date, PanchangamDate] = {}
        for row in panchangam_dates:
            if row.verified and row.record_state is RecordState.ACTIVE:
                current = source_by_date.get(row.gregorian_date)
                if current is None or (row.source_version, row.source_label) > (current.source_version, current.source_label):
                    source_by_date[row.gregorian_date] = row
        source_rows = sorted(source_by_date.values(), key=lambda row: row.gregorian_date)
        source_end = source_rows[-1].gregorian_date if source_rows else None
        if series.recurrence_mode in {
            RecurrenceMode.PANCHANGAM_AMAVASYA,
            RecurrenceMode.PANCHANGAM_NAKSHATRA,
            RecurrenceMode.PANCHANGAM_TITHI,
        }:
            target_end = min(target_end, source_end) if source_end else target_end
        effective_horizon_date = target_end
        dates = self._matching_dates(series, target_end, source_rows)
        existing_by_key = {item.occurrence_key: item for item in existing}
        occurrences: list[GeneratedOccurrence] = []
        for local_date in dates:
            key = f"{series.series_id}|{local_date.isoformat()}"
            preserved = existing_by_key.get(key)
            if preserved and preserved.occurrence_override:
                occurrences.append(preserved)
            else:
                occurrences.append(GeneratedOccurrence(
                    occurrence_key=key, local_date=local_date,
                    start_time=series.default_start_time,
                    generated_from_series_version=series.series_version,
                    occurrence_override=False,
                ))
        if series.recurrence_mode in {
            RecurrenceMode.PANCHANGAM_AMAVASYA,
            RecurrenceMode.PANCHANGAM_NAKSHATRA,
            RecurrenceMode.PANCHANGAM_TITHI,
        } and source_end is None:
            return SeriesGenerationResult(occurrences=[], health_status=SeriesHealthStatus.ERROR,
                                          health_reason="No verified Panchangam source rows are available.", source_coverage_end=None,
                                          effective_horizon_date=effective_horizon_date)
        if source_end and source_end < max(series.end_date or series.start_date, system_horizon_date or series.start_date) and series.recurrence_mode.name.startswith("PANCHANGAM"):
            status = SeriesHealthStatus.WARNING
            reason = f"Panchangam source coverage ends on {source_end.isoformat()} before the requested horizon."
        elif not occurrences and series.recurrence_mode is not RecurrenceMode.NONE:
            status = SeriesHealthStatus.WARNING
            reason = "No future occurrence matched the current series rule."
        else:
            status = SeriesHealthStatus.HEALTHY
            reason = f"Generated {len(occurrences)} occurrence(s) through {occurrences[-1].local_date.isoformat()}" if occurrences else "No occurrence is required."
        return SeriesGenerationResult(occurrences=occurrences, health_status=status, health_reason=reason,
                                      source_coverage_end=source_end, effective_horizon_date=effective_horizon_date)

    def _matching_dates(self, series: EventSeriesDefinition, target_end: date, source_rows: list[PanchangamDate]) -> list[date]:
        mode = series.recurrence_mode
        if mode is RecurrenceMode.NONE:
            return [series.start_date] if series.start_date <= target_end else []
        if mode is RecurrenceMode.GREGORIAN_MONTHLY_DAY:
            day = self._config_int(series, "day", series.start_date.day)
            return [current for current in self._each_day(series.start_date, target_end)
                    if current.day == day]
        if mode is RecurrenceMode.GREGORIAN_ANNUAL_DATE:
            month = self._config_int(series, "month", series.start_date.month)
            day = self._config_int(series, "day", series.start_date.day)
            return [current for current in self._each_day(series.start_date, target_end)
                    if current.month == month and current.day == day]
        if mode is RecurrenceMode.CUSTOM_INTERVAL:
            interval = self._config_int(series, "intervalDays", 1)
            return list(self._step_days(series.start_date, target_end, interval))
        config = series.recurrence_config
        def matches(row: PanchangamDate) -> bool:
            if mode is RecurrenceMode.PANCHANGAM_AMAVASYA:
                return row.is_amavasya
            if mode is RecurrenceMode.PANCHANGAM_NAKSHATRA:
                return row.nakshatra == config.get("nakshatra")
            return row.masa == config.get("masa") and row.paksha == config.get("paksha") and row.tithi == config.get("tithi")
        return [row.gregorian_date for row in source_rows if series.start_date <= row.gregorian_date <= target_end and matches(row)]

    @staticmethod
    def _config_int(series: EventSeriesDefinition, key: str, default: int) -> int:
        value = series.recurrence_config.get(key, default)
        if not isinstance(value, int) or value < 1:
            raise ValueError(f"{key} must be a positive integer")
        return value

    @staticmethod
    def _each_day(start: date, end: date):
        current = start
        while current <= end:
            yield current
            current += timedelta(days=1)

    @staticmethod
    def _step_days(start: date, end: date, interval: int):
        current = start
        while current <= end:
            yield current
            current += timedelta(days=interval)
