import Dexie, { type Table } from "dexie";
import type { AssignmentStatus, CalendarQueueOperation, CalendarSyncStatus, EventSummary, ImportantDateMode, OperationalConflictStatus, Role, SeriesHealthStatus, TaskStatus } from "../domain/enums";

export type FamilyTradition = "TAMIL" | "KANNADA" | "TELUGU" | "MALAYALAM";
export interface PanchangamRitualProfileRecord { familyTradition?: FamilyTradition; requiresLineageDetails: boolean; gotra?: string; pravara?: string; janmaNakshatra?: string; janmaRashi?: string; previousAnnualObservanceDate?: string; }
export interface ClientRecord { id: string; displayName: string; familyName?: string; preferredLanguage?: string; preferredContactMethod?: string; addressLine?: string; locality?: string; city?: string; postalCode?: string; mapsUrl?: string; generalNotes?: string; panchangamRitualProfile?: PanchangamRitualProfileRecord; recordState?: string; version: number; }
export interface ClientContactRecord { id: string; clientId: string; contactType: "PHONE" | "EMAIL"; contactValue: string; label?: string; isPrimary: boolean; whatsAppEnabled: boolean; version: number; }
export interface ClientImportantDateRecord { id: string; clientId: string; label: string; dateMode: ImportantDateMode; gregorianMonth: number; gregorianDay: number; linkedEventSeriesId?: string; notes?: string; recordState?: string; version: number; }
export interface PanchangamDateRecord { id: string; gregorianDate: string; timezone: string; panchangamProfileId?: string; calendarTradition?: string; vara?: string; masa?: string; solarMasa?: string; tamilMasa?: string; paksha?: string; tithi?: string; tithiStartLocal?: string; tithiEndLocal?: string; nakshatra?: string; nakshatraStartLocal?: string; nakshatraEndLocal?: string; yoga?: string; karana?: string; isAmavasya: boolean; sourceLabel?: string; sourceVersion: string; sourceRevision?: string; sunriseLocal?: string; sunsetLocal?: string; panchangamDayStartLocal?: string; panchangamDayEndLocal?: string; sourceWarningJSON?: string; boundaryAuditJSON?: string; rahuKalamJSON?: string; yamagandamJSON?: string; gulikaKalamJSON?: string; durmuhurthamJSON?: string; varjyamJSON?: string; abhijitJSON?: string; verified: boolean; recordState?: string; version: number; }
export interface EventDetailRecord extends EventSummary { id: string; version: number; }
export interface AssignmentRecord { id: string; eventId: string; colleagueId: string; assignedRole: string; assignmentStatus: AssignmentStatus; assistantNote?: string; version: number; }
export interface TaskRecord { id: string; title: string; status: TaskStatus; relatedEntityType: "EVENT" | "CLIENT" | "ASSIGNMENT" | "INTAKE" | "NONE"; relatedEntityId?: string; assignedUserId?: string; isBlocking: boolean; waitingOn?: string; note?: string; version: number; }
export interface IntakeRequestRecord { id: string; requestType: string; submitterName?: string; clientName?: string; requestedDate?: string; requestedTime?: string; intakeStatus: string; notes?: string; version: number; }
export interface ConflictRecord { id: string; eventId: string; relatedEventId?: string; conflictType: string; severity: string; reasonCode: string; reason: string; suggestedAction: string; status: OperationalConflictStatus; version: number; }
export interface CalendarQueueRecord { id: string; eventId: string; operation: CalendarQueueOperation; status: CalendarSyncStatus; attemptCount: number; nextAttemptAt?: string; lastErrorCode?: string; lastErrorMessage?: string; version: number; }
export interface EventSeriesRecord { id: string; clientId?: string; title: string; health: SeriesHealthStatus; healthReason?: string; lastGeneratedAt?: string; lastCalculatedAt?: string; version: number; }
export interface ColleagueRecord { id: string; displayName: string; roleDescription?: string; seniority?: string; area?: string; notes?: string; recordState?: string; version: number; }
export interface ColleagueContactRecord { id: string; colleagueId: string; contactType: "PHONE" | "EMAIL"; contactValue: string; label?: string; isPrimary: boolean; whatsAppEnabled: boolean; version: number; }
export interface EventTypeRecord { id: string; name: string; defaultDurationMinutes?: number; defaultPreparationNote?: string; defaultRequirements?: string; recordState?: string; sortOrder: number; version: number; }
export interface UserRecord { id: string; googleSubject: string; email: string; displayName: string; role: Role; colleagueId?: string; active: boolean; authorizationVersion: number; version: number; }
export type PendingMutationStatus = "PENDING" | "NEEDS_REVIEW";
export interface PendingMutation { requestId: string; entityType: string; entityId?: string; operation: string; baseVersion?: number; payload: unknown; createdAt: string; retryCount: number; nextAttemptAt?: string; lastError?: string; status: PendingMutationStatus; optimisticPrevious?: unknown | null; }
export interface SyncState { id: "current"; cursor: number; environment: string; subject: string; datasetGeneration: string; lastSyncAt?: string; }
export interface OutboxLease { id: "flush"; owner: string; expiresAt: string; }
export interface LocalSeedProgress { label: string; percent: number; detail: string; }

export const VAKYA_SOURCE_VERSION = "v24.12.0-local-solar-masa";
export const VAKYA_SOURCE_START_DATE = "2026-12-14";
export const VAKYA_SOURCE_END_DATE = "2036-12-13";
export const VAKYA_SOURCE_ROW_COUNT = 3653;

export class VadhiyarDatabase extends Dexie {
  clients!: Table<ClientRecord, string>; clientDetails!: Table<ClientContactRecord, string>; clientImportantDates!: Table<ClientImportantDateRecord, string>;
  panchangamDates!: Table<PanchangamDateRecord, string>;
  colleagues!: Table<ColleagueRecord, string>; colleagueDetails!: Table<ColleagueContactRecord, string>;
  events!: Table<EventSummary, string>; eventDetails!: Table<EventDetailRecord, string>;
  eventSeries!: Table<EventSeriesRecord, string>;
  assignments!: Table<AssignmentRecord, string>;
  tasks!: Table<TaskRecord, string>;
  intakeRequests!: Table<IntakeRequestRecord, string>;
  eventTypes!: Table<EventTypeRecord, string>;
  users!: Table<UserRecord, string>;
  detectedConflicts!: Table<ConflictRecord, string>;
  calendarQueue!: Table<CalendarQueueRecord, string>;
  pendingMutations!: Table<PendingMutation, string>; syncState!: Table<SyncState, string>;
  outboxLeases!: Table<OutboxLease, string>;

  constructor(identity: { environment: string; googleSubject: string; datasetGeneration: string }) {
    super(databaseName(identity));
    this.version(1).stores({
      clients: "id", clientDetails: "id", colleagues: "id", events: "id", eventDetails: "id",
      eventSeries: "id", assignments: "id, eventId", tasks: "id", intakeRequests: "id", eventTypes: "id",
      detectedConflicts: "id, eventId", calendarQueue: "id, eventId", pendingMutations: "requestId", syncState: "id",
    });
    this.version(2).stores({ colleagueDetails: "id, colleagueId" });
    this.version(3).stores({ clientImportantDates: "id, clientId" });
    this.version(4).stores({ users: "id" });
    this.version(5).stores({ outboxLeases: "id" });
    this.version(6).stores({ panchangamDates: "id, gregorianDate, sourceVersion" });
  }
}

export function databaseName(identity: { environment: string; googleSubject: string; datasetGeneration: string }): string {
  return `vadhiyar-${identity.environment}-${identity.googleSubject}-${identity.datasetGeneration}`;
}

function todayInDefaultTimezone(): string {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Kolkata", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(new Date());
  const values = Object.fromEntries(parts.filter((part) => part.type !== "literal").map((part) => [part.type, part.value]));
  return `${values.year}-${values.month}-${values.day}`;
}

async function loadVakyaPanchangamDates(): Promise<PanchangamDateRecord[]> {
  const module = await import("../data/vakya-panchangam.json");
  return (module.default as Array<Record<string, unknown>>).map((row) => ({
    id: String(row.PanchangamDateID),
    gregorianDate: String(row.GregorianDate),
    timezone: String(row.Timezone),
    panchangamProfileId: String(row.PanchangamProfileID),
    calendarTradition: String(row.CalendarTradition),
    vara: String(row.Vara ?? ""),
    masa: String(row.Masa ?? ""),
    solarMasa: String(row.SolarMasa ?? ""),
    tamilMasa: String(row.TamilMasa ?? ""),
    paksha: String(row.Paksha ?? ""),
    tithi: String(row.Tithi ?? ""),
    tithiStartLocal: String(row.TithiStartLocal ?? ""),
    tithiEndLocal: String(row.TithiEndLocal ?? ""),
    nakshatra: String(row.Nakshatra ?? ""),
    nakshatraStartLocal: String(row.NakshatraStartLocal ?? ""),
    nakshatraEndLocal: String(row.NakshatraEndLocal ?? ""),
    yoga: String(row.Yoga ?? ""),
    karana: String(row.Karana ?? ""),
    isAmavasya: row.IsAmavasya === true,
    sourceLabel: String(row.SourceLabel),
    sourceVersion: String(row.SourceVersion),
    sourceRevision: String(row.SourceRevision),
    sunriseLocal: String(row.SunriseLocal ?? ""),
    sunsetLocal: String(row.SunsetLocal ?? ""),
    panchangamDayStartLocal: String(row.PanchangamDayStartLocal ?? ""),
    panchangamDayEndLocal: String(row.PanchangamDayEndLocal ?? ""),
    sourceWarningJSON: String(row.SourceWarningJSON ?? "[]"),
    boundaryAuditJSON: String(row.BoundaryAuditJSON ?? "{}"),
    rahuKalamJSON: String(row.RahuKalamJSON ?? ""),
    yamagandamJSON: String(row.YamagandamJSON ?? ""),
    gulikaKalamJSON: String(row.GulikaKalamJSON ?? ""),
    durmuhurthamJSON: String(row.DurmuhurthamJSON ?? ""),
    varjyamJSON: String(row.VarjyamJSON ?? ""),
    abhijitJSON: String(row.AbhijitJSON ?? ""),
    verified: row.Verified === true,
    recordState: String(row.RecordState ?? "INCOMPLETE"),
    version: Number(row.Version ?? 1),
  }));
}

export async function seedLocalFixtures(db: VadhiyarDatabase, role: Role, onProgress?: (progress: LocalSeedProgress) => void): Promise<void> {
  onProgress?.({ label: "Preparing local workspace", percent: 8, detail: "Opening the browser cache." });
  const fixtureDate = todayInDefaultTimezone();
  const fixtureStart = `${fixtureDate}T01:00:00.000Z`;
  const fixtureEnd = `${fixtureDate}T02:00:00.000Z`;
  const secondFixtureStart = `${fixtureDate}T05:00:00.000Z`;
  const secondFixtureEnd = `${fixtureDate}T06:00:00.000Z`;
  const fixtureCalculatedAt = `${fixtureDate}T00:00:00.000Z`;
  const secondFixtureCalculatedAt = `${fixtureDate}T00:05:00.000Z`;
  await db.events.clear();
  await db.clients.clear();
  await db.clientDetails.clear();
  await db.assignments.clear();
  await db.colleagues.clear();
  await db.tasks.clear();
  await db.intakeRequests.clear();
  await db.eventTypes.clear();
  onProgress?.({ label: "Preparing local workspace", percent: 20, detail: "Loading cached ceremony records." });
  await db.clients.bulkPut(role === "ASSISTANT" ? [{ id: "client-1", displayName: "Demo Srinivasan Family", locality: "Whitefield", version: 1 }] : [
    { id: "client-1", displayName: "Demo Srinivasan Family", locality: "Whitefield", version: 1 },
    { id: "client-2", displayName: "Demo Narayan Family", locality: "Varthur", version: 1 },
  ]);
  await db.clientDetails.bulkPut(role === "ASSISTANT" ? [{ id: "contact-1", clientId: "client-1", contactType: "PHONE", contactValue: "+91 90000 00001", label: "Primary", isPrimary: true, whatsAppEnabled: true, version: 1 }] : [
    { id: "contact-1", clientId: "client-1", contactType: "PHONE", contactValue: "+91 90000 00001", label: "Primary", isPrimary: true, whatsAppEnabled: true, version: 1 },
    { id: "contact-1-email", clientId: "client-1", contactType: "EMAIL", contactValue: "demo.srinivasan@example.test", label: "Email", isPrimary: false, whatsAppEnabled: false, version: 1 },
    { id: "contact-2", clientId: "client-2", contactType: "PHONE", contactValue: "+91 90000 00002", label: "Primary", isPrimary: true, whatsAppEnabled: false, version: 1 },
  ]);
  await db.clientImportantDates.clear();
  await db.clientImportantDates.put({ id: "important-date-1", clientId: "client-1", label: "Demo anniversary", dateMode: "GREGORIAN_ANNUAL", gregorianMonth: 8, gregorianDay: 15, notes: "Demo fixture date.", recordState: "ACTIVE", version: 1 });
  await ensureVakyaPanchangamCache(db, (progress) => onProgress?.({ ...progress, percent: Math.min(85, progress.percent) }));
  await db.events.bulkPut(role === "ASSISTANT" ? [{ id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Demo Srinivasan Family", clientId: "client-1", location: "Whitefield", mapsUrl: "https://maps.example.test/demo-whitefield", startDateTimeUtc: fixtureStart, endDateTimeUtc: fixtureEnd, timezone: "Asia/Kolkata", requirements: "Demo requirements.", assistantVisibleNotes: "Demo visible note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "CONFIRMED", readinessStatus: "READY", lastOperationalCalculatedAt: fixtureCalculatedAt, version: 1 }] : [
    { id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Demo Srinivasan Family", clientId: "client-1", location: "Whitefield", mapsUrl: "https://maps.example.test/demo-whitefield", startDateTimeUtc: fixtureStart, endDateTimeUtc: fixtureEnd, timezone: "Asia/Kolkata", requirements: "Demo requirements.", assistantVisibleNotes: "Demo visible note.", internalNotes: "Demo internal note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "CONFIRMED", readinessStatus: "READY", lastOperationalCalculatedAt: fixtureCalculatedAt, version: 1 },
    { id: "fixture-2", time: "10:30", title: "Upanayanam", client: "Demo Narayan Family", clientId: "client-2", location: "Varthur", mapsUrl: "https://maps.example.test/demo-varthur", startDateTimeUtc: secondFixtureStart, endDateTimeUtc: secondFixtureEnd, timezone: "Asia/Kolkata", requirements: "Demo requirements.", assistantVisibleNotes: "Demo visible note.", internalNotes: "Demo internal note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "PENDING", readinessStatus: "AT_RISK", reason: "Assistant confirmation is pending.", lastOperationalCalculatedAt: secondFixtureCalculatedAt, version: 1 },
  ]);
  await db.colleagues.clear();
  await db.colleagues.put({ id: "colleague-ramesh", displayName: "Demo Ramesh", roleDescription: "Assistant purohit", area: "Whitefield", recordState: "ACTIVE", version: 1 });
  await db.colleagueDetails.clear();
  await db.colleagueDetails.put({ id: "colleague-contact-1", colleagueId: "colleague-ramesh", contactType: "PHONE", contactValue: "+91 90000 00003", isPrimary: true, whatsAppEnabled: true, version: 1 });
  await db.eventTypes.put({ id: "event-type-homam", name: "Demo Homam", defaultDurationMinutes: 60, defaultRequirements: "Demo ritual requirements.", recordState: "ACTIVE", sortOrder: 1, version: 1 });
  await db.assignments.put({ id: "assignment-1", eventId: "fixture-1", colleagueId: "colleague-ramesh", assignedRole: "ASSISTANT", assignmentStatus: "CONFIRMED", assistantNote: "Demo fixture assignment.", version: 1 });
  if (role === "ADMIN") await db.assignments.put({ id: "assignment-2", eventId: "fixture-2", colleagueId: "colleague-ramesh", assignedRole: "ASSISTANT", assignmentStatus: "PENDING", assistantNote: "Awaiting demo assistant confirmation.", version: 1 });
  await db.tasks.put(role === "ADMIN"
    ? { id: "task-1", title: "Confirm demo client details", status: "WAITING", relatedEntityType: "EVENT", relatedEntityId: "fixture-2", isBlocking: true, waitingOn: "client confirmation", version: 1 }
    : { id: "task-2", title: "Review demo ceremony note", status: "OPEN", relatedEntityType: "EVENT", relatedEntityId: "fixture-1", assignedUserId: "fixture-assistant", isBlocking: false, version: 1 });
  if (role === "ADMIN") await db.intakeRequests.bulkPut([
    { id: "intake-1", requestType: "NEW_CLIENT", submitterName: "Demo Form Submitter", clientName: "Demo Intake Family", requestedDate: "2026-08-15", intakeStatus: "NEW", notes: "Demo quarantined request.", version: 1 },
    { id: "intake-2", requestType: "UPDATE_REQUEST", submitterName: "Demo Correction Submitter", clientName: "Demo Correction Request", intakeStatus: "IN_REVIEW", notes: "Demo request to confirm corrected details.", version: 1 },
  ]);
  await db.detectedConflicts.clear();
  if (role === "ADMIN") await db.detectedConflicts.put({ id: "conflict-1", eventId: "fixture-2", conflictType: "TIME_BUFFER", severity: "WARNING", reasonCode: "TIME_BUFFER", reason: "Demo travel buffer requires review.", suggestedAction: "Review the assignment schedule.", status: "OPEN", version: 1 });
  await db.calendarQueue.clear();
  if (role === "ADMIN") await db.calendarQueue.put({ id: "calendar-queue-1", eventId: "fixture-2", operation: "CREATE", status: "FAILED", attemptCount: 1, lastErrorCode: "CALENDAR_NOT_CONFIGURED", lastErrorMessage: "Demo Calendar setup is not configured.", version: 1 });
  await db.eventSeries.clear();
  if (role === "ADMIN") await db.eventSeries.put({ id: "series-1", clientId: "client-1", title: "Demo Amavasya observance", health: "WARNING", healthReason: "Curated source coverage ends before the required horizon.", lastGeneratedAt: new Date().toISOString(), lastCalculatedAt: new Date().toISOString(), version: 2 });
  await db.syncState.put({ id: "current", cursor: 0, environment: "local", subject: "fixture-user", datasetGeneration: "fixture", lastSyncAt: new Date().toISOString() });
  onProgress?.({ label: "Workspace ready", percent: 100, detail: "Cached data is ready for offline-first use." });
}

/**
 * Populate only the non-sensitive, curated Vakya calendar cache.
 *
 * This is deliberately separate from demo workspace seeding so the browser-only
 * production pilot can show Panchangam data without fabricating clients,
 * ceremonies, or assignments.
 */
export async function ensureVakyaPanchangamCache(db: VadhiyarDatabase, onProgress?: (progress: LocalSeedProgress) => void): Promise<void> {
  const cachedPanchangam = await db.panchangamDates.toArray();
  const cacheMatchesSource = cachedPanchangam.length === VAKYA_SOURCE_ROW_COUNT
    && cachedPanchangam[0]?.sourceVersion === VAKYA_SOURCE_VERSION
    && cachedPanchangam[0]?.gregorianDate === VAKYA_SOURCE_START_DATE
    && cachedPanchangam.at(-1)?.gregorianDate === VAKYA_SOURCE_END_DATE
    && cachedPanchangam[0]?.boundaryAuditJSON?.includes('"yogaEndLocal"')
    && cachedPanchangam[0]?.boundaryAuditJSON?.includes('"karanaEndLocal"');
  if (cacheMatchesSource) {
    onProgress?.({ label: "Vakya Panchangam ready", percent: 100, detail: `${cachedPanchangam.length.toLocaleString()} daily records already cached.` });
    return;
  }
  await db.panchangamDates.clear();
  const rows = await loadVakyaPanchangamDates();
  for (let offset = 0; offset < rows.length; offset += 500) {
    const count = Math.min(offset + 500, rows.length);
    await db.panchangamDates.bulkPut(rows.slice(offset, count));
    onProgress?.({ label: "Caching Vakya Panchangam", percent: Math.round((count / rows.length) * 100), detail: `${count.toLocaleString()} of ${rows.length.toLocaleString()} daily records cached.` });
  }
}
