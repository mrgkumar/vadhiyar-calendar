from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from app.auth.models import ApplicationUser
from app.authorization.policy import is_admin
from app.domain.ritual_profile import validate_client_ritual_profile
from app.models.enums import CalendarSyncStatus, ClientConfirmationStatus, EventLifecycleStatus, OccurrenceSource, RecordState, RecurrenceMode, SeriesHealthStatus
from app.repositories.transactional import MutationRequest, TransactionalInMemorySheetsRepository
from app.recurrence.service import EventSeriesDefinition, GeneratedOccurrence, PanchangamDate, RecurrenceGenerator
from app.services.clients import ClientNotFoundError
from app.services.events import EventNotFoundError
from app.services.panchangam import PanchangamCandidateRequest, PanchangamCandidateResult, apply_event_type_requirements, find_panchangam_candidates


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


class PanchangamImportResult(BaseModel):
    preview: bool
    received: int
    accepted: int
    written: int
    warnings: list[str] = Field(default_factory=list)


class PanchangamReconciliationPreview(BaseModel):
    fingerprint: str
    additions: list[str] = Field(default_factory=list)
    updates: list[str] = Field(default_factory=list)
    removals: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    requires_approval: bool = True


class EventSeriesCreate(BaseModel):
    client_id: UUID
    event_type_id: UUID | None = None
    title: str = Field(min_length=1)
    recurrence_mode: RecurrenceMode
    recurrence_config: dict[str, Any] = Field(default_factory=dict)
    start_date: date
    end_date: date | None = None
    default_start_time: time
    default_duration_minutes: int = Field(default=60, ge=1)
    default_location: str | None = None
    default_maps_url: str | None = None
    default_requirements: str | None = None
    default_coverage_required: bool = False


class SeriesMutationResult(BaseModel):
    series_id: UUID
    version: int
    replayed: bool = False


class SeriesGenerationResult(BaseModel):
    series_id: UUID
    generated: int
    preserved_overrides: int
    health_status: SeriesHealthStatus
    health_reason: str
    source_coverage_end: date | None = None
    generation_horizon_date: date | None = None
    replayed: bool = False


class SeriesReconciliationPreview(BaseModel):
    series_id: UUID
    current_version: int
    fingerprint: str
    additions: list[str] = Field(default_factory=list)
    removals: list[str] = Field(default_factory=list)
    preserved_overrides: list[str] = Field(default_factory=list)
    health_status: SeriesHealthStatus
    health_reason: str
    requires_approval: bool = True


class SeriesReconciliationResult(BaseModel):
    series_id: UUID
    version: int
    added: int
    archived: int
    preserved_overrides: int
    health_status: SeriesHealthStatus
    health_reason: str
    replayed: bool = False


class SeriesNotFoundError(KeyError):
    pass


class ReconciliationRequiredError(ValueError):
    pass


class SeriesService:
    def __init__(self, repository: TransactionalInMemorySheetsRepository, default_timezone: str = "Asia/Kolkata") -> None:
        self.repository = repository
        self.generator = RecurrenceGenerator()
        try:
            self.default_timezone = ZoneInfo(default_timezone)
        except Exception as error:
            raise ValueError(f"invalid default timezone: {default_timezone}") from error

    def list_panchangam(self, user: ApplicationUser) -> list[dict[str, Any]]:
        return [dict(row) for row in self.repository.list_rows("PanchangamDates") if not row.get("DeletedAt")]

    def candidate_dates(self, user: ApplicationUser, request: PanchangamCandidateRequest) -> PanchangamCandidateResult:
        self._require_admin(user)
        if request.event_type_id:
            event_type = self.repository.get_row("EventTypes", request.event_type_id)
            if event_type is None or event_type.get("DeletedAt"):
                raise ValueError("eventTypeId does not reference an active event type")
            request = apply_event_type_requirements(request, event_type)
        rows = [dict(row) for row in self.repository.list_rows("PanchangamDates") if not row.get("DeletedAt")]
        return find_panchangam_candidates(rows, request)

    def list_series(self, user: ApplicationUser) -> list[dict[str, Any]]:
        return [dict(row) for row in self.repository.list_rows("EventSeries") if not row.get("DeletedAt")]

    def get_series(self, user: ApplicationUser, series_id: UUID) -> dict[str, Any] | None:
        row = self.repository.get_row("EventSeries", series_id)
        if row is None or row.get("DeletedAt"):
            return None
        return dict(row)

    def health(self, series_id: UUID) -> dict[str, Any]:
        row = self.repository.get_row("EventSeries", series_id)
        if row is None or row.get("DeletedAt"):
            raise SeriesNotFoundError(series_id)
        return {
            "seriesId": str(series_id),
            "healthStatus": row["SeriesHealthStatus"],
            "healthReason": row["SeriesHealthReasonJSON"],
        }

    def import_panchangam(self, user: ApplicationUser, records: list[dict[str, Any]], *, apply: bool, request_id: UUID,
                          now: datetime | None = None) -> PanchangamImportResult:
        self._require_admin(user)
        warnings: list[str] = []
        normalized: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for index, source in enumerate(records):
            try:
                row = self._normalize_panchangam(source, user, index, now=now)
                if row["PanchangamDateID"] in seen_ids:
                    warnings.append(f"record {index}: duplicate Panchangam source row in this import was skipped")
                    continue
                seen_ids.add(row["PanchangamDateID"])
                child_request_id = uuid5(NAMESPACE_URL, f"{request_id}/{row['PanchangamDateID']}")
                existing = self.repository.get_row("PanchangamDates", UUID(row["PanchangamDateID"]))
                if existing and not existing.get("DeletedAt") and self.repository.get_processed(child_request_id) is None:
                    warnings.append(f"record {index}: Panchangam source row already exists and was skipped")
                    continue
                normalized.append(row)
            except ValueError as error: warnings.append(f"record {index}: {error}")
        warnings.extend(self._panchangam_coverage_warnings(normalized, now=now))
        if not apply:
            return PanchangamImportResult(preview=True, received=len(records), accepted=len(normalized), written=0, warnings=warnings)
        requests = [MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/{row['PanchangamDateID']}"), user_id=user.user_id, user_email=user.email,
            action="panchangam.import", entity_type="PanchangamDates", entity_id=UUID(row["PanchangamDateID"]), operation="CREATE", record=row) for row in normalized]
        if requests: self.repository.apply_batch(requests, now=now)
        return PanchangamImportResult(preview=False, received=len(records), accepted=len(normalized), written=len(requests), warnings=warnings)

    def preview_panchangam_reconciliation(self, user: ApplicationUser, records: list[dict[str, Any]], *, now: datetime | None = None) -> PanchangamReconciliationPreview:
        """Diff source rows without writing; the append-only importer never applies these updates."""
        self._require_admin(user)
        normalized: list[dict[str, Any]] = []
        warnings: list[str] = []
        seen: set[str] = set()
        for index, source in enumerate(records):
            try:
                row = self._normalize_panchangam(source, user, index, now=now)
                if row["PanchangamDateID"] in seen:
                    warnings.append(f"record {index}: duplicate Panchangam source row was skipped")
                    continue
                seen.add(row["PanchangamDateID"])
                normalized.append(row)
            except ValueError as error:
                warnings.append(f"record {index}: {error}")
        additions: list[str] = []
        updates: list[str] = []
        for row in normalized:
            existing = self.repository.get_row("PanchangamDates", UUID(row["PanchangamDateID"]))
            if existing is None or existing.get("DeletedAt"):
                additions.append(row["PanchangamDateID"])
                continue
            comparable_keys = set(row) - {"PanchangamDateID", "ImportedAt", "RecordState", "Version", "CreatedAt", "CreatedBy", "UpdatedAt", "UpdatedBy", "DeletedAt"}
            if any(existing.get(key) != row.get(key) for key in comparable_keys):
                updates.append(row["PanchangamDateID"])
        fingerprint = hashlib.sha256(json.dumps({"additions": sorted(additions), "updates": sorted(updates), "removals": [], "warnings": warnings}, sort_keys=True).encode()).hexdigest()
        return PanchangamReconciliationPreview(fingerprint=fingerprint, additions=additions, updates=updates, removals=[], warnings=warnings, requiresApproval=bool(updates))

    @staticmethod
    def _panchangam_coverage_warnings(records: list[dict[str, Any]], *, now: datetime | None) -> list[str]:
        """Report source gaps without inventing or mutating any dates."""
        grouped: dict[tuple[str, str], list[date]] = {}
        for row in records:
            try:
                key = (str(row["PanchangamProfileID"]), str(row["SourceVersion"]))
                grouped.setdefault(key, []).append(date.fromisoformat(str(row["GregorianDate"])))
            except (KeyError, TypeError, ValueError):
                continue
        horizon = (now or datetime.now(UTC)).astimezone(UTC).date() + timedelta(days=365)
        warnings: list[str] = []
        for (profile_id, source_version), dates in grouped.items():
            ordered = sorted(set(dates))
            for previous, current in zip(ordered, ordered[1:]):
                if current - previous > timedelta(days=1):
                    warnings.append(
                        f"PANCHANGAM_SOURCE_GAP: profile {profile_id} source {source_version} has no curated rows between {previous.isoformat()} and {current.isoformat()}"
                    )
            if ordered and ordered[-1] < horizon:
                warnings.append(
                    f"PANCHANGAM_SOURCE_COVERAGE_END_BEFORE_HORIZON: profile {profile_id} source {source_version} ends on {ordered[-1].isoformat()}; required horizon is {horizon.isoformat()}"
                )
        return warnings

    def create_series(self, user: ApplicationUser, data: EventSeriesCreate, *, request_id: UUID, now: datetime | None = None) -> SeriesMutationResult:
        self._require_admin(user)
        definition = EventSeriesDefinition(series_id=uuid5(NAMESPACE_URL, f"vadhiyar/series/{request_id}"), recurrence_mode=data.recurrence_mode,
            recurrence_config=data.recurrence_config, start_date=data.start_date, end_date=data.end_date, default_start_time=data.default_start_time)
        series_id = definition.series_id
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        row = {"EventSeriesID": str(series_id), "ClientID": str(data.client_id), "EventTypeID": str(data.event_type_id) if data.event_type_id else None,
            "Title": data.title, "RecurrenceMode": data.recurrence_mode.value, "RecurrenceConfigJSON": data.recurrence_config,
            "StartDate": data.start_date.isoformat(), "EndDate": data.end_date.isoformat() if data.end_date else None, "GenerationHorizonDate": None,
            "DefaultStartTime": data.default_start_time.isoformat(), "DefaultDurationMinutes": data.default_duration_minutes, "DefaultLocation": data.default_location,
            "DefaultMapsURL": data.default_maps_url, "DefaultRequirements": data.default_requirements, "DefaultCoverageRequired": data.default_coverage_required,
            "SeriesHealthStatus": SeriesHealthStatus.NOT_EVALUATED.value,
            "SeriesHealthReasonJSON": [], "LastGeneratedAt": None, "LastCalculatedAt": timestamp, "RecordState": RecordState.ACTIVE.value,
            "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None}
        request = MutationRequest(request_id=request_id, user_id=user.user_id, user_email=user.email, action="series.create", entity_type="EventSeries", entity_id=series_id, operation="CREATE", record=row)
        if self.repository.get_processed(request_id) is not None:
            result = self.repository.apply(request, now=now)
        else:
            client = self.repository.get_row("Clients", data.client_id)
            if client is None or client.get("DeletedAt") or client.get("RecordState") == RecordState.ARCHIVED.value:
                raise ClientNotFoundError(data.client_id)
            if data.event_type_id:
                event_type = self.repository.get_row("EventTypes", data.event_type_id)
                if event_type is None or event_type.get("DeletedAt") or event_type.get("RecordState") == RecordState.ARCHIVED.value:
                    raise EventNotFoundError(data.event_type_id)
                validate_client_ritual_profile(client, event_type)
            result = self.repository.apply(request, now=now)
        return SeriesMutationResult(series_id=series_id, version=result.version, replayed=result.replayed)

    def generate(self, user: ApplicationUser, series_id: UUID, *, request_id: UUID, now: datetime | None = None) -> SeriesGenerationResult:
        self._require_admin(user)
        series = self.repository.get_row("EventSeries", series_id)
        if series is None or series.get("DeletedAt"): raise SeriesNotFoundError(series_id)
        prior = self.repository.get_processed(uuid5(NAMESPACE_URL, f"{request_id}/series"))
        if prior is not None:
            rows = [row for row in self.repository.list_rows("Events") if str(row.get("EventSeriesID")) == str(series_id) and not row.get("DeletedAt")]
            health = SeriesHealthStatus(str(series.get("SeriesHealthStatus", "NOT_EVALUATED")))
            reason = (series.get("SeriesHealthReasonJSON") or [{}])[0].get("explanation", "")
            horizon = date.fromisoformat(str(series.get("GenerationHorizonDate"))) if series.get("GenerationHorizonDate") else None
            return SeriesGenerationResult(series_id=series_id, generated=len(rows), preserved_overrides=sum(bool(row.get("OccurrenceOverride")) for row in rows), health_status=health, health_reason=reason, generation_horizon_date=horizon, replayed=True)
        definition = EventSeriesDefinition(series_id=series_id, recurrence_mode=RecurrenceMode(str(series["RecurrenceMode"])), recurrence_config=series.get("RecurrenceConfigJSON") or {},
            start_date=date.fromisoformat(str(series["StartDate"])), end_date=date.fromisoformat(str(series["EndDate"])) if series.get("EndDate") else None,
            # GenerationHorizonDate is an output/freshness marker, not a
            # constraint on the next rolling generation run.
            generation_horizon_date=None,
            default_start_time=time.fromisoformat(str(series["DefaultStartTime"])), series_version=int(series.get("Version", 1)))
        panchangam = [self._panchangam(row) for row in self.repository.list_rows("PanchangamDates") if not row.get("DeletedAt")]
        existing_events = [row for row in self.repository.list_rows("Events") if str(row.get("EventSeriesID")) == str(series_id) and not row.get("DeletedAt")]
        existing = [GeneratedOccurrence(occurrence_key=str(row["OccurrenceKey"]), local_date=datetime.fromisoformat(str(row["StartDateTimeUTC"])).astimezone(self.default_timezone).date(), start_time=datetime.fromisoformat(str(row["StartDateTimeUTC"])).astimezone(self.default_timezone).time(), occurrence_source=OccurrenceSource(str(row["OccurrenceSource"])), generated_from_series_version=int(row.get("GeneratedFromSeriesVersion") or 1), occurrence_override=_as_bool(row.get("OccurrenceOverride"))) for row in existing_events]
        generation_now = (now or datetime.now(UTC)).astimezone(UTC)
        generated = self.generator.generate(definition, panchangam_dates=panchangam, existing=existing,
                                            system_horizon_date=(generation_now.date() + timedelta(days=365)))
        existing_by_key = {str(row.get("OccurrenceKey")): row for row in existing_events}
        mutations: list[MutationRequest] = []
        for occurrence in generated.occurrences:
            event_id = uuid5(NAMESPACE_URL, f"vadhiyar/occurrence/{occurrence.occurrence_key}")
            start = datetime.combine(occurrence.local_date, occurrence.start_time, tzinfo=self.default_timezone).astimezone(UTC)
            end = start + timedelta(minutes=int(series.get("DefaultDurationMinutes") or 60))
            existing_row = existing_by_key.get(occurrence.occurrence_key)
            if existing_row is not None:
                # A generated occurrence follows the current series rule until
                # explicitly overridden. Completed history is immutable even
                # when a later generation sees a changed source/rule.
                if occurrence.occurrence_override or existing_row.get("LifecycleStatus") == EventLifecycleStatus.COMPLETED.value:
                    continue
                patch: dict[str, Any] = {}
                if existing_row.get("StartDateTimeUTC") != start.isoformat():
                    patch["StartDateTimeUTC"] = start.isoformat()
                if existing_row.get("EndDateTimeUTC") != end.isoformat():
                    patch["EndDateTimeUTC"] = end.isoformat()
                if existing_row.get("GeneratedFromSeriesVersion") != occurrence.generated_from_series_version:
                    patch["GeneratedFromSeriesVersion"] = occurrence.generated_from_series_version
                if patch:
                    mutations.append(MutationRequest(
                        request_id=uuid5(NAMESPACE_URL, f"{request_id}/update/{occurrence.occurrence_key}"),
                        user_id=user.user_id, user_email=user.email, action="series.update_event",
                        entity_type="Events", entity_id=event_id, operation="UPDATE", record=patch,
                        expected_version=int(existing_row.get("Version", 1))))
                continue
            record = self._event_record(event_id, series, occurrence, start, end, user, timezone=self.default_timezone.key, now=now)
            mutations.append(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/{occurrence.occurrence_key}"), user_id=user.user_id, user_email=user.email, action="series.generate_event", entity_type="Events", entity_id=event_id, operation="CREATE", record=record))
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        series_patch = {"SeriesHealthStatus": generated.health_status.value, "SeriesHealthReasonJSON": [{"code": generated.health_status.value, "explanation": generated.health_reason}], "GenerationHorizonDate": generated.effective_horizon_date.isoformat() if generated.effective_horizon_date else None, "LastGeneratedAt": timestamp, "LastCalculatedAt": timestamp}
        mutations.append(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/series"), user_id=user.user_id, user_email=user.email, action="series.generate", entity_type="EventSeries", entity_id=series_id, operation="UPDATE", record=series_patch, expected_version=int(series["Version"])))
        results = self.repository.apply_batch(mutations, now=now) if mutations else []
        return SeriesGenerationResult(series_id=series_id, generated=len(generated.occurrences), preserved_overrides=sum(1 for item in generated.occurrences if item.occurrence_override), health_status=generated.health_status, health_reason=generated.health_reason, source_coverage_end=generated.source_coverage_end, generation_horizon_date=generated.effective_horizon_date, replayed=bool(results and all(item.replayed for item in results)))

    def preview_reconciliation(self, series_id: UUID, patch: dict[str, Any]) -> SeriesReconciliationPreview:
        series = self.repository.get_row("EventSeries", series_id)
        if series is None or series.get("DeletedAt"):
            raise SeriesNotFoundError(series_id)
        candidate = self._patched_series(series, patch)
        generated, existing_events = self._candidate_occurrences(candidate, series_id)
        existing_by_key = {str(row.get("OccurrenceKey")): row for row in existing_events}
        generated_keys = {item.occurrence_key for item in generated.occurrences}
        additions = sorted(generated_keys - existing_by_key.keys())
        preserved = sorted(key for key, row in existing_by_key.items() if row.get("OccurrenceOverride") and key not in generated_keys)
        preserved += sorted(item.occurrence_key for item in generated.occurrences if item.occurrence_override)
        preserved = sorted(set(preserved))
        removals = sorted(key for key, row in existing_by_key.items() if key not in generated_keys and not row.get("OccurrenceOverride"))
        fingerprint = self._reconciliation_fingerprint(int(series.get("Version", 1)), patch, additions, removals, preserved)
        return SeriesReconciliationPreview(series_id=series_id, current_version=int(series.get("Version", 1)), fingerprint=fingerprint,
            additions=additions, removals=removals, preserved_overrides=preserved, health_status=generated.health_status,
            health_reason=generated.health_reason)

    def reconcile(self, user: ApplicationUser, series_id: UUID, patch: dict[str, Any], *, expected_version: int,
                  preview_fingerprint: str, approved: bool, request_id: UUID, now: datetime | None = None) -> SeriesReconciliationResult:
        self._require_admin(user)
        if not approved:
            raise ReconciliationRequiredError("explicit approval is required before applying recurrence reconciliation")
        root_request_id = uuid5(NAMESPACE_URL, f"{request_id}/series")
        intent_fingerprint = self._reconciliation_intent_fingerprint(series_id, expected_version, patch, preview_fingerprint, approved)
        prior = self.repository.get_processed(root_request_id)
        if prior is not None:
            current = self.repository.get_row("EventSeries", series_id)
            if current is None or current.get("DeletedAt"):
                raise SeriesNotFoundError(series_id)
            replay = self.repository.apply(MutationRequest(
                request_id=root_request_id, user_id=user.user_id, user_email=user.email,
                action="series.reconcile", entity_type="EventSeries", entity_id=series_id,
                operation="UPDATE", record={}, expected_version=max(1, prior.version - 1),
                idempotency_fingerprint_override=intent_fingerprint), now=now)
            health = SeriesHealthStatus(str(current.get("SeriesHealthStatus", SeriesHealthStatus.NOT_EVALUATED.value)))
            reason = (current.get("SeriesHealthReasonJSON") or [{}])[0].get("explanation", "")
            return SeriesReconciliationResult(series_id=series_id, version=replay.version, added=0, archived=0,
                preserved_overrides=0, health_status=health, health_reason=reason, replayed=replay.replayed)
        current = self.repository.get_row("EventSeries", series_id)
        if current is None or current.get("DeletedAt"):
            raise SeriesNotFoundError(series_id)
        if int(current.get("Version", 1)) != expected_version:
            raise ReconciliationRequiredError("series changed after preview; request a new reconciliation preview")
        preview = self.preview_reconciliation(series_id, patch)
        if preview.fingerprint != preview_fingerprint:
            raise ReconciliationRequiredError("reconciliation preview no longer matches the requested approval")
        candidate = self._patched_series(current, patch)
        generated, existing_events = self._candidate_occurrences(candidate, series_id)
        existing_by_key = {str(row.get("OccurrenceKey")): row for row in existing_events}
        mutations: list[MutationRequest] = []
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        for occurrence in generated.occurrences:
            if occurrence.occurrence_key in existing_by_key:
                continue
            event_id = uuid5(NAMESPACE_URL, f"vadhiyar/occurrence/{occurrence.occurrence_key}")
            start = datetime.combine(occurrence.local_date, occurrence.start_time, tzinfo=self.default_timezone).astimezone(UTC)
            end = start + timedelta(minutes=int(candidate.get("DefaultDurationMinutes") or 60))
            mutations.append(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/{occurrence.occurrence_key}"), user_id=user.user_id, user_email=user.email,
                action="series.reconcile_event", entity_type="Events", entity_id=event_id, operation="CREATE",
                record=self._event_record(event_id, candidate, occurrence, start, end, user, timezone=self.default_timezone.key, now=now)))
        for row in existing_events:
            key = str(row.get("OccurrenceKey"))
            if key in preview.removals:
                mutations.append(MutationRequest(request_id=uuid5(NAMESPACE_URL, f"{request_id}/archive/{key}"), user_id=user.user_id, user_email=user.email,
                    action="series.reconcile_archive_event", entity_type="Events", entity_id=UUID(str(row["EventID"])), operation="DELETE", record={}, expected_version=int(row.get("Version", 1))))
        series_patch = {key: candidate[key] for key in ("RecurrenceMode", "RecurrenceConfigJSON", "StartDate", "EndDate", "DefaultStartTime", "DefaultDurationMinutes", "DefaultLocation", "DefaultMapsURL", "DefaultRequirements", "DefaultCoverageRequired") if candidate.get(key) != current.get(key)}
        series_patch.update({"SeriesHealthStatus": generated.health_status.value, "SeriesHealthReasonJSON": [{"code": generated.health_status.value, "explanation": generated.health_reason}], "LastCalculatedAt": timestamp})
        mutations.append(MutationRequest(request_id=root_request_id, user_id=user.user_id, user_email=user.email,
            action="series.reconcile", entity_type="EventSeries", entity_id=series_id, operation="UPDATE", record=series_patch,
            expected_version=expected_version, idempotency_fingerprint_override=intent_fingerprint))
        results = self.repository.apply_batch(mutations, now=now)
        return SeriesReconciliationResult(series_id=series_id, version=results[-1].version, added=len(preview.additions), archived=len(preview.removals),
            preserved_overrides=len(preview.preserved_overrides), health_status=generated.health_status, health_reason=generated.health_reason,
            replayed=bool(results and all(item.replayed for item in results)))

    @staticmethod
    def _require_admin(user: ApplicationUser) -> None:
        if not is_admin(user):
            raise PermissionError("only administrators may mutate recurrence data")

    def _candidate_occurrences(self, series: dict[str, Any], series_id: UUID) -> tuple[Any, list[dict[str, Any]]]:
        definition = EventSeriesDefinition(series_id=series_id, recurrence_mode=RecurrenceMode(str(series["RecurrenceMode"])), recurrence_config=series.get("RecurrenceConfigJSON") or {},
            start_date=date.fromisoformat(str(series["StartDate"])), end_date=date.fromisoformat(str(series["EndDate"])) if series.get("EndDate") else None,
            generation_horizon_date=None,
            default_start_time=time.fromisoformat(str(series["DefaultStartTime"])), series_version=int(series.get("Version", 1)))
        existing_events = [row for row in self.repository.list_rows("Events") if str(row.get("EventSeriesID")) == str(series_id) and not row.get("DeletedAt")]
        existing = [GeneratedOccurrence(occurrence_key=str(row["OccurrenceKey"]), local_date=datetime.fromisoformat(str(row["StartDateTimeUTC"])).astimezone(self.default_timezone).date(), start_time=datetime.fromisoformat(str(row["StartDateTimeUTC"])).astimezone(self.default_timezone).time(), occurrence_source=OccurrenceSource(str(row["OccurrenceSource"])), generated_from_series_version=int(row.get("GeneratedFromSeriesVersion") or 1), occurrence_override=_as_bool(row.get("OccurrenceOverride"))) for row in existing_events]
        panchangam = [self._panchangam(row) for row in self.repository.list_rows("PanchangamDates") if not row.get("DeletedAt")]
        return self.generator.generate(definition, panchangam_dates=panchangam, existing=existing, system_horizon_date=(datetime.now(UTC).date() + timedelta(days=365))), existing_events

    @staticmethod
    def _patched_series(series: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
        aliases = {"recurrenceMode": "RecurrenceMode", "recurrenceConfig": "RecurrenceConfigJSON", "startDate": "StartDate", "endDate": "EndDate", "defaultStartTime": "DefaultStartTime", "defaultDurationMinutes": "DefaultDurationMinutes", "defaultLocation": "DefaultLocation", "defaultMapsUrl": "DefaultMapsURL", "defaultRequirements": "DefaultRequirements", "defaultCoverageRequired": "DefaultCoverageRequired"}
        candidate = dict(series)
        for key, value in patch.items():
            column = aliases.get(key, key)
            if column not in aliases.values():
                raise ValueError(f"series field is not reconciliation-editable: {key}")
            candidate[column] = value
        if isinstance(candidate.get("RecurrenceMode"), RecurrenceMode): candidate["RecurrenceMode"] = candidate["RecurrenceMode"].value
        if isinstance(candidate.get("StartDate"), date): candidate["StartDate"] = candidate["StartDate"].isoformat()
        if isinstance(candidate.get("EndDate"), date): candidate["EndDate"] = candidate["EndDate"].isoformat()
        if isinstance(candidate.get("DefaultStartTime"), time): candidate["DefaultStartTime"] = candidate["DefaultStartTime"].isoformat()
        return candidate

    @staticmethod
    def _reconciliation_fingerprint(version: int, patch: dict[str, Any], additions: list[str], removals: list[str], preserved: list[str]) -> str:
        payload = {"version": version, "patch": patch, "additions": additions, "removals": removals, "preserved": preserved}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()

    @staticmethod
    def _reconciliation_intent_fingerprint(series_id: UUID, expected_version: int, patch: dict[str, Any],
                                            preview_fingerprint: str, approved: bool) -> str:
        payload = {"operation": "RECONCILE", "series_id": str(series_id), "expected_version": expected_version,
                   "patch": patch, "preview_fingerprint": preview_fingerprint, "approved": approved}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()

    @staticmethod
    def _normalize_panchangam(source: dict[str, Any], user: ApplicationUser, index: int, *, now: datetime | None) -> dict[str, Any]:
        def field(camel: str, sheet: str, default: Any = None) -> Any:
            return source.get(camel) if source.get(camel) is not None else source.get(sheet, default)

        value = field("gregorianDate", "GregorianDate")
        if not value: raise ValueError("GregorianDate is required")
        parsed = date.fromisoformat(str(value))
        source_label = str(field("sourceLabel", "SourceLabel", "") or "")
        source_version = str(field("sourceVersion", "SourceVersion", "") or "")
        if not source_label or not source_version: raise ValueError("sourceLabel and sourceVersion are required")
        profile_id = str(field("panchangamProfileId", "PanchangamProfileID", "") or "")
        tradition = str(field("calendarTradition", "CalendarTradition", "") or "")
        source_revision = str(field("sourceRevision", "SourceRevision", "") or "")
        if not profile_id: raise ValueError("PanchangamProfileID is required")
        if not tradition: raise ValueError("CalendarTradition is required")
        if not source_revision: raise ValueError("SourceRevision is required")
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        item_id = uuid5(NAMESPACE_URL, f"vadhiyar/panchangam/{source_label}/{source_version}/{parsed.isoformat()}")
        return {
            "PanchangamDateID": str(item_id), "GregorianDate": parsed.isoformat(),
            "Timezone": field("timezone", "Timezone", "Asia/Kolkata") or "Asia/Kolkata",
            "PanchangamProfileID": profile_id, "CalendarTradition": tradition,
            "Vara": field("vara", "Vara", ""), "Masa": field("masa", "Masa"), "Paksha": field("paksha", "Paksha"),
            "Tithi": field("tithi", "Tithi"), "TithiStartLocal": field("tithiStartLocal", "TithiStartLocal", ""), "TithiEndLocal": field("tithiEndLocal", "TithiEndLocal", ""),
            "Nakshatra": field("nakshatra", "Nakshatra"), "NakshatraStartLocal": field("nakshatraStartLocal", "NakshatraStartLocal", ""), "NakshatraEndLocal": field("nakshatraEndLocal", "NakshatraEndLocal", ""),
            "Yoga": field("yoga", "Yoga", ""), "Karana": field("karana", "Karana", ""), "IsAmavasya": _as_bool(field("isAmavasya", "IsAmavasya", False)),
            "SourceLabel": source_label, "SourceVersion": source_version, "SourceRevision": source_revision,
            "SunriseLocal": field("sunriseLocal", "SunriseLocal", ""), "SunsetLocal": field("sunsetLocal", "SunsetLocal", ""),
            "PanchangamDayStartLocal": field("panchangamDayStartLocal", "PanchangamDayStartLocal", ""), "PanchangamDayEndLocal": field("panchangamDayEndLocal", "PanchangamDayEndLocal", ""),
            "SourceWarningJSON": field("sourceWarningJSON", "SourceWarningJSON", "[]"), "BoundaryAuditJSON": field("boundaryAuditJSON", "BoundaryAuditJSON", "{}"),
            "RahuKalamJSON": field("rahuKalamJSON", "RahuKalamJSON", "{}"), "YamagandamJSON": field("yamagandamJSON", "YamagandamJSON", "{}"), "GulikaKalamJSON": field("gulikaKalamJSON", "GulikaKalamJSON", "{}"),
            "DurmuhurthamJSON": field("durmuhurthamJSON", "DurmuhurthamJSON", "{}"), "VarjyamJSON": field("varjyamJSON", "VarjyamJSON", "{}"), "AbhijitJSON": field("abhijitJSON", "AbhijitJSON", "{}"),
            "Verified": _as_bool(field("verified", "Verified", False)), "ImportedAt": timestamp, "RecordState": RecordState.ACTIVE.value,
            "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None,
        }

    @staticmethod
    def _panchangam(row: dict[str, Any]) -> PanchangamDate:
        return PanchangamDate(gregorian_date=date.fromisoformat(str(row["GregorianDate"])), timezone=str(row["Timezone"]), masa=row.get("Masa"), paksha=row.get("Paksha"), tithi=row.get("Tithi"), nakshatra=row.get("Nakshatra"), is_amavasya=_as_bool(row.get("IsAmavasya")), source_label=str(row["SourceLabel"]), source_version=str(row["SourceVersion"]), verified=_as_bool(row.get("Verified")), record_state=RecordState(str(row.get("RecordState", "ACTIVE"))))

    @staticmethod
    def _event_record(event_id: UUID, series: dict[str, Any], occurrence: GeneratedOccurrence, start: datetime, end: datetime, user: ApplicationUser, *, timezone: str, now: datetime | None) -> dict[str, Any]:
        timestamp = (now or datetime.now(UTC)).astimezone(UTC).isoformat()
        coverage_required = _as_bool(series.get("DefaultCoverageRequired", False))
        return {"EventID": str(event_id), "EventSeriesID": str(series["EventSeriesID"]), "OccurrenceKey": occurrence.occurrence_key, "OccurrenceSource": OccurrenceSource.SERIES_GENERATED.value, "OccurrenceOverride": occurrence.occurrence_override, "GeneratedFromSeriesVersion": occurrence.generated_from_series_version, "ClientID": str(series["ClientID"]), "EventTypeID": series.get("EventTypeID"), "Title": series["Title"], "StartDateTimeUTC": start.isoformat(), "EndDateTimeUTC": end.isoformat(), "Timezone": timezone, "Location": series.get("DefaultLocation"), "LocationPending": not bool(series.get("DefaultLocation")), "MapsURL": series.get("DefaultMapsURL"), "LifecycleStatus": EventLifecycleStatus.TENTATIVE.value, "ClientConfirmationStatus": ClientConfirmationStatus.UNKNOWN.value, "AssistantCoverageStatus": "UNASSIGNED" if coverage_required else "NOT_REQUIRED", "CoverageRequired": coverage_required, "ReadinessStatus": "NOT_EVALUATED", "ReadinessReasonJSON": [{"code": "LIFECYCLE_NOT_CONFIRMED", "explanation": "The generated occurrence requires confirmation before operation."}], "LastOperationalCalculatedAt": timestamp, "Requirements": series.get("DefaultRequirements"), "AssistantVisibleNotes": None, "InternalNotes": None, "CalendarProjectionRequired": False, "CalendarEventID": None, "CalendarSyncStatus": CalendarSyncStatus.NOT_REQUIRED.value, "Version": 1, "CreatedAt": timestamp, "CreatedBy": str(user.user_id), "UpdatedAt": timestamp, "UpdatedBy": str(user.user_id), "DeletedAt": None}


class SeriesServiceUnavailable(RuntimeError):
    pass


class UnavailableSeriesService:
    def list_panchangam(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def list_series(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def get_series(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def health(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def import_panchangam(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def candidate_dates(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def create_series(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def generate(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def preview_reconciliation(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
    def reconcile(self, *args, **kwargs): raise SeriesServiceUnavailable("authoritative recurrence repository is not configured")
