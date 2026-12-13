import { z } from "zod";
import type { BootstrapPayload, DeltaChange, DeltaPage, SyncEntity, SyncTransport } from "../sync/types";
import type { ReadinessReason } from "../domain/enums";

const operationSchema = z.enum(["UPSERT", "DELETE", "REVOKE", "RESET"]);
const backendChangeSchema = z.object({
  entity_type: z.string(), entity_id: z.string().uuid(), operation: operationSchema,
  payload: z.unknown().nullable().optional(), record_version: z.number(), detail_version: z.number(),
});
const backendDeltaSchema = z.object({ cursor: z.number(), next_cursor: z.number(), dataset_generation: z.string(), has_more: z.boolean(), changes: z.array(backendChangeSchema) });
const backendBootstrapSchema = z.object({ environment: z.string(), dataset_generation: z.string(), cursor: z.number(), records: z.record(z.string(), z.array(z.record(z.string(), z.unknown()))) });

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) { super(message); this.name = "ApiError"; }
}

type FetchLike = typeof fetch;

export class HttpSyncTransport implements SyncTransport {
  constructor(private readonly apiOrigin: string, private readonly fetcher: FetchLike = fetch) {}

  async fetchBootstrap(): Promise<BootstrapPayload> {
    const response = await this.request("/bootstrap");
    const payload = backendBootstrapSchema.parse(await response.json());
    return { cursor: payload.cursor, datasetGeneration: payload.dataset_generation, records: mapBootstrapRecords(payload.records) };
  }

  async fetchDelta(cursor: number, limit: number): Promise<DeltaPage> {
    const response = await this.request(`/sync?cursor=${encodeURIComponent(cursor)}&limit=${encodeURIComponent(limit)}`);
    const payload = backendDeltaSchema.parse(await response.json());
    return { cursor: payload.next_cursor, datasetGeneration: payload.dataset_generation, hasMore: payload.has_more, changes: payload.changes.map(mapChange) };
  }

  private async request(path: string): Promise<Response> {
    const response = await this.fetcher(`${this.apiOrigin.replace(/\/$/, "")}/api/v1${path}`, { credentials: "include", headers: { Accept: "application/json" } });
    if (!response.ok) throw new ApiError(response.status, `API request failed: ${response.status}`);
    return response;
  }
}

export function createHttpSyncTransport(): HttpSyncTransport {
  const origin = import.meta.env.VITE_API_ORIGIN;
  if (!origin) throw new Error("VITE_API_ORIGIN is required for network synchronization");
  return new HttpSyncTransport(origin);
}

function mapChange(change: z.infer<typeof backendChangeSchema>): DeltaChange {
  return { operation: change.operation, entityType: mapEntity(change.entity_type), entityId: change.entity_id, recordVersion: change.record_version, detailVersion: change.detail_version, payload: change.payload == null ? undefined : mapRecord(mapEntity(change.entity_type), change.payload) };
}

function mapBootstrapRecords(records: Record<string, Array<Record<string, unknown>>>): BootstrapPayload["records"] {
  const result: BootstrapPayload["records"] = {};
  for (const [name, rows] of Object.entries(records)) {
    const entity = mapEntity(name);
    if (entity in result || rows.length) result[entity] = rows.map((row) => mapRecord(entity, row)) as never;
  }
  return result;
}

function mapEntity(name: string): SyncEntity {
  const mapping: Record<string, SyncEntity> = {
    Clients: "clients", ClientContacts: "clientDetails", ClientImportantDates: "clientImportantDates", PanchangamDates: "panchangamDates", Colleagues: "colleagues", Events: "events",
    EventAssignments: "assignments", ColleagueContacts: "colleagueDetails", Tasks: "tasks", EventSeries: "eventSeries", EventTypes: "eventTypes",
    DetectedConflicts: "detectedConflicts", IntakeRequests: "intakeRequests", CalendarSyncQueue: "calendarQueue", Users: "users",
  };
  const entity = mapping[name];
  if (!entity) throw new Error(`unsupported sync entity: ${name}`);
  return entity;
}

function mapRecord(entity: SyncEntity, input: unknown): Record<string, unknown> {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error(`invalid ${entity} sync record`);
  const row = input as Record<string, unknown>;
  const idKey: Record<SyncEntity, string> = {
    clients: "ClientID", clientDetails: "ClientContactID", clientImportantDates: "ClientImportantDateID", panchangamDates: "PanchangamDateID", colleagues: "ColleagueID", events: "EventID", eventDetails: "EventID",
    eventSeries: "EventSeriesID", assignments: "AssignmentID", colleagueDetails: "ColleagueContactID", tasks: "TaskID", eventTypes: "EventTypeID", detectedConflicts: "ConflictID", intakeRequests: "IntakeRequestID", calendarQueue: "QueueID", users: "UserID",
  };
  const id = row.id ?? row[idKey[entity]];
  if (typeof id !== "string") throw new Error(`sync ${entity} record has no ID`);
  if (entity === "events") {
    const reasons = typeof row.ReadinessReasonJSON === "string" ? safeJson(row.ReadinessReasonJSON) : row.ReadinessReasonJSON;
    const readinessReasons = normalizeReadinessReasons(reasons);
    const firstReason = readinessReasons[0]?.explanation;
    return { id, time: String(row.StartDateTimeUTC ?? "").slice(11, 16), title: String(row.Title ?? ""), client: String(row.ClientID ?? ""), ...(typeof row.ClientID === "string" ? { clientId: row.ClientID } : {}), ...(typeof row.EventTypeID === "string" ? { eventTypeId: row.EventTypeID } : {}), ...(typeof row.StartDateTimeUTC === "string" ? { startDateTimeUtc: row.StartDateTimeUTC } : {}), ...(typeof row.EndDateTimeUTC === "string" ? { endDateTimeUtc: row.EndDateTimeUTC } : {}), ...(typeof row.Timezone === "string" ? { timezone: row.Timezone } : {}), location: String(row.Location ?? ""), locationPending: asBool(row.LocationPending), ...(typeof row.MapsURL === "string" ? { mapsUrl: row.MapsURL } : {}), ...(typeof row.Requirements === "string" ? { requirements: row.Requirements } : {}), ...(typeof row.AssistantVisibleNotes === "string" ? { assistantVisibleNotes: row.AssistantVisibleNotes } : {}), ...(typeof row.InternalNotes === "string" ? { internalNotes: row.InternalNotes } : {}), calendarProjectionRequired: asBool(row.CalendarProjectionRequired), coverageRequired: asBool(row.CoverageRequired), lifecycleStatus: row.LifecycleStatus, clientConfirmationStatus: row.ClientConfirmationStatus, coverageStatus: row.AssistantCoverageStatus, readinessStatus: row.ReadinessStatus, readinessReasons, ...(firstReason ? { reason: firstReason } : {}), ...(typeof row.LastOperationalCalculatedAt === "string" ? { lastOperationalCalculatedAt: row.LastOperationalCalculatedAt } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "clients") {
    const ritualProfile = typeof row.PanchangamRitualProfileJSON === "string" ? safeJson(row.PanchangamRitualProfileJSON) : undefined;
    return { id, displayName: String(row.DisplayName ?? ""), familyName: typeof row.FamilyName === "string" ? row.FamilyName : undefined, preferredLanguage: typeof row.PreferredLanguage === "string" ? row.PreferredLanguage : undefined, preferredContactMethod: typeof row.PreferredContactMethod === "string" ? row.PreferredContactMethod : undefined, addressLine: typeof row.AddressLine === "string" ? row.AddressLine : undefined, locality: typeof row.Locality === "string" ? row.Locality : undefined, city: typeof row.City === "string" ? row.City : undefined, postalCode: typeof row.PostalCode === "string" ? row.PostalCode : undefined, mapsUrl: typeof row.MapsURL === "string" ? row.MapsURL : undefined, generalNotes: typeof row.GeneralNotes === "string" ? row.GeneralNotes : undefined, ...(ritualProfile && typeof ritualProfile === "object" && !Array.isArray(ritualProfile) ? { panchangamRitualProfile: ritualProfile } : {}), recordState: typeof row.RecordState === "string" ? row.RecordState : undefined, version: Number(row.Version ?? 1) };
  }
  if (entity === "clientDetails") {
    return { id, clientId: String(row.ClientID ?? ""), contactType: row.ContactType === "EMAIL" ? "EMAIL" : "PHONE", contactValue: String(row.ContactValue ?? ""), label: typeof row.Label === "string" ? row.Label : undefined, isPrimary: asBool(row.IsPrimary), whatsAppEnabled: asBool(row.WhatsAppEnabled), version: Number(row.Version ?? 1) };
  }
  if (entity === "clientImportantDates") {
    return { id, clientId: String(row.ClientID ?? ""), label: String(row.Label ?? ""), dateMode: "GREGORIAN_ANNUAL", gregorianMonth: Number(row.GregorianMonth ?? 0), gregorianDay: Number(row.GregorianDay ?? 0), ...(typeof row.LinkedEventSeriesID === "string" ? { linkedEventSeriesId: row.LinkedEventSeriesID } : {}), ...(typeof row.Notes === "string" ? { notes: row.Notes } : {}), ...(typeof row.RecordState === "string" ? { recordState: row.RecordState } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "panchangamDates") {
    return { id, gregorianDate: String(row.GregorianDate ?? ""), timezone: String(row.Timezone ?? ""), ...(typeof row.PanchangamProfileID === "string" ? { panchangamProfileId: row.PanchangamProfileID } : {}), ...(typeof row.CalendarTradition === "string" ? { calendarTradition: row.CalendarTradition } : {}), ...(typeof row.Vara === "string" ? { vara: row.Vara } : {}), ...(typeof row.Masa === "string" ? { masa: row.Masa } : {}), ...(typeof row.Paksha === "string" ? { paksha: row.Paksha } : {}), ...(typeof row.Tithi === "string" ? { tithi: row.Tithi } : {}), ...(typeof row.TithiStartLocal === "string" ? { tithiStartLocal: row.TithiStartLocal } : {}), ...(typeof row.TithiEndLocal === "string" ? { tithiEndLocal: row.TithiEndLocal } : {}), ...(typeof row.Nakshatra === "string" ? { nakshatra: row.Nakshatra } : {}), ...(typeof row.NakshatraStartLocal === "string" ? { nakshatraStartLocal: row.NakshatraStartLocal } : {}), ...(typeof row.NakshatraEndLocal === "string" ? { nakshatraEndLocal: row.NakshatraEndLocal } : {}), ...(typeof row.Yoga === "string" ? { yoga: row.Yoga } : {}), ...(typeof row.Karana === "string" ? { karana: row.Karana } : {}), isAmavasya: asBool(row.IsAmavasya), ...(typeof row.SourceLabel === "string" ? { sourceLabel: row.SourceLabel } : {}), sourceVersion: String(row.SourceVersion ?? ""), ...(typeof row.SourceRevision === "string" ? { sourceRevision: row.SourceRevision } : {}), ...(typeof row.SunriseLocal === "string" ? { sunriseLocal: row.SunriseLocal } : {}), ...(typeof row.SunsetLocal === "string" ? { sunsetLocal: row.SunsetLocal } : {}), ...(typeof row.PanchangamDayStartLocal === "string" ? { panchangamDayStartLocal: row.PanchangamDayStartLocal } : {}), ...(typeof row.PanchangamDayEndLocal === "string" ? { panchangamDayEndLocal: row.PanchangamDayEndLocal } : {}), ...(typeof row.SourceWarningJSON === "string" ? { sourceWarningJSON: row.SourceWarningJSON } : {}), ...(typeof row.BoundaryAuditJSON === "string" ? { boundaryAuditJSON: row.BoundaryAuditJSON } : {}), ...(typeof row.RahuKalamJSON === "string" ? { rahuKalamJSON: row.RahuKalamJSON } : {}), ...(typeof row.YamagandamJSON === "string" ? { yamagandamJSON: row.YamagandamJSON } : {}), ...(typeof row.GulikaKalamJSON === "string" ? { gulikaKalamJSON: row.GulikaKalamJSON } : {}), ...(typeof row.DurmuhurthamJSON === "string" ? { durmuhurthamJSON: row.DurmuhurthamJSON } : {}), ...(typeof row.VarjyamJSON === "string" ? { varjyamJSON: row.VarjyamJSON } : {}), ...(typeof row.AbhijitJSON === "string" ? { abhijitJSON: row.AbhijitJSON } : {}), verified: asBool(row.Verified), ...(typeof row.RecordState === "string" ? { recordState: row.RecordState } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "assignments") {
    return { id, eventId: String(row.EventID ?? ""), colleagueId: String(row.ColleagueID ?? ""), assignedRole: String(row.AssignedRole ?? ""), assignmentStatus: row.AssignmentStatus, ...(typeof row.AssistantNote === "string" ? { assistantNote: row.AssistantNote } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "tasks") {
    return { id, title: String(row.Title ?? ""), status: row.TaskStatus, relatedEntityType: row.RelatedEntityType ?? "NONE", ...(typeof row.RelatedEntityID === "string" ? { relatedEntityId: row.RelatedEntityID } : {}), ...(typeof row.AssignedUserID === "string" ? { assignedUserId: row.AssignedUserID } : {}), isBlocking: asBool(row.IsBlocking), ...(typeof row.WaitingOn === "string" ? { waitingOn: row.WaitingOn } : {}), ...(typeof row.Note === "string" ? { note: row.Note } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "intakeRequests") {
    return { id, requestType: String(row.RequestType ?? ""), ...(typeof row.SubmitterName === "string" ? { submitterName: row.SubmitterName } : {}), ...(typeof row.ClientName === "string" ? { clientName: row.ClientName } : {}), ...(typeof row.RequestedDate === "string" ? { requestedDate: row.RequestedDate } : {}), ...(typeof row.RequestedTime === "string" ? { requestedTime: row.RequestedTime } : {}), intakeStatus: String(row.IntakeStatus ?? "NEW"), ...(typeof row.Notes === "string" ? { notes: row.Notes } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "detectedConflicts") {
    return { id, eventId: String(row.EventID ?? ""), ...(typeof row.RelatedEventID === "string" ? { relatedEventId: row.RelatedEventID } : {}), conflictType: String(row.ConflictType ?? ""), severity: String(row.Severity ?? "WARNING"), reasonCode: String(row.ReasonCode ?? ""), reason: String(row.ReasonText ?? ""), suggestedAction: String(row.SuggestedAction ?? "Review the operational warning."), status: String(row.ConflictStatus ?? "OPEN"), version: Number(row.Version ?? 1) };
  }
  if (entity === "calendarQueue") {
    return { id, eventId: String(row.EventID ?? ""), operation: row.Operation, status: row.Status, attemptCount: Number(row.AttemptCount ?? 0), ...(typeof row.NextAttemptAt === "string" ? { nextAttemptAt: row.NextAttemptAt } : {}), ...(typeof row.LastErrorCode === "string" ? { lastErrorCode: row.LastErrorCode } : {}), ...(typeof row.LastErrorMessage === "string" ? { lastErrorMessage: row.LastErrorMessage } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "colleagues") {
    return { id, displayName: String(row.DisplayName ?? ""), ...(typeof row.RoleDescription === "string" ? { roleDescription: row.RoleDescription } : {}), ...(typeof row.Seniority === "string" ? { seniority: row.Seniority } : {}), ...(typeof row.Area === "string" ? { area: row.Area } : {}), ...(typeof row.Notes === "string" ? { notes: row.Notes } : {}), ...(typeof row.RecordState === "string" ? { recordState: row.RecordState } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "colleagueDetails") {
    return { id, colleagueId: String(row.ColleagueID ?? ""), contactType: row.ContactType === "EMAIL" ? "EMAIL" : "PHONE", contactValue: String(row.ContactValue ?? ""), label: typeof row.Label === "string" ? row.Label : undefined, isPrimary: asBool(row.IsPrimary), whatsAppEnabled: asBool(row.WhatsAppEnabled), version: Number(row.Version ?? 1) };
  }
  if (entity === "eventTypes") {
    const duration = row.DefaultDurationMinutes === undefined || row.DefaultDurationMinutes === null || row.DefaultDurationMinutes === "" ? undefined : Number(row.DefaultDurationMinutes);
    return { id, name: String(row.Name ?? ""), ...(duration !== undefined && Number.isFinite(duration) ? { defaultDurationMinutes: duration } : {}), ...(typeof row.DefaultPreparationNote === "string" ? { defaultPreparationNote: row.DefaultPreparationNote } : {}), ...(typeof row.DefaultRequirements === "string" ? { defaultRequirements: row.DefaultRequirements } : {}), ...(typeof row.RecordState === "string" ? { recordState: row.RecordState } : {}), sortOrder: Number(row.SortOrder ?? 0), version: Number(row.Version ?? 1) };
  }
  if (entity === "eventSeries") {
    const reasons = typeof row.SeriesHealthReasonJSON === "string" ? safeJson(row.SeriesHealthReasonJSON) : row.SeriesHealthReasonJSON;
    const firstReason = Array.isArray(reasons) && reasons[0] && typeof reasons[0] === "object" ? (reasons[0] as Record<string, unknown>).explanation : undefined;
    return { id, ...(typeof row.ClientID === "string" ? { clientId: row.ClientID } : {}), title: String(row.Title ?? ""), health: row.SeriesHealthStatus ?? "NOT_EVALUATED", ...(typeof firstReason === "string" ? { healthReason: firstReason } : {}), ...(typeof row.LastGeneratedAt === "string" ? { lastGeneratedAt: row.LastGeneratedAt } : {}), ...(typeof row.LastCalculatedAt === "string" ? { lastCalculatedAt: row.LastCalculatedAt } : {}), version: Number(row.Version ?? 1) };
  }
  if (entity === "users") {
    return { id, googleSubject: String(row.GoogleSubject ?? ""), email: String(row.Email ?? ""), displayName: String(row.DisplayName ?? ""), role: row.Role === "ASSISTANT" ? "ASSISTANT" : "ADMIN", ...(typeof row.ColleagueID === "string" ? { colleagueId: row.ColleagueID } : {}), active: asBool(row.Active), authorizationVersion: Number(row.AuthorizationVersion ?? 1), version: Number(row.Version ?? 1) };
  }
  return { id, version: row.Version ?? 1, ...row };
}

function safeJson(value: string): unknown {
  try { return JSON.parse(value); } catch { return []; }
}

function normalizeReadinessReasons(value: unknown): ReadinessReason[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item): ReadinessReason[] => {
    if (!item || typeof item !== "object") return [];
    const record = item as Record<string, unknown>;
    if (typeof record.code !== "string" || typeof record.explanation !== "string") return [];
    return [{ code: record.code, explanation: record.explanation }];
  });
}

function asBool(value: unknown): boolean { return value === true || ["TRUE", "1", "YES"].includes(String(value).toUpperCase()); }
