import Dexie, { type Table } from "dexie";
import type { AssignmentStatus, CalendarQueueOperation, CalendarSyncStatus, EventSummary, ImportantDateMode, OperationalConflictStatus, Role, SeriesHealthStatus, TaskStatus } from "../domain/enums";

export type FamilyTradition = "TAMIL" | "KANNADA" | "TELUGU" | "MALAYALAM";
export interface PanchangamRitualProfileRecord { familyTradition?: FamilyTradition; requiresLineageDetails: boolean; gotra?: string; pravara?: string; janmaNakshatra?: string; janmaRashi?: string; previousAnnualObservanceDate?: string; }
export interface ClientRecord { id: string; displayName: string; familyName?: string; preferredLanguage?: string; preferredContactMethod?: string; addressLine?: string; locality?: string; city?: string; postalCode?: string; mapsUrl?: string; generalNotes?: string; panchangamRitualProfile?: PanchangamRitualProfileRecord; recordState?: string; version: number; }
export interface ClientContactRecord { id: string; clientId: string; contactType: "PHONE" | "EMAIL"; contactValue: string; label?: string; isPrimary: boolean; whatsAppEnabled: boolean; version: number; }
export interface ClientImportantDateRecord { id: string; clientId: string; label: string; dateMode: ImportantDateMode; gregorianMonth: number; gregorianDay: number; linkedEventSeriesId?: string; notes?: string; recordState?: string; version: number; }
export interface PanchangamDateRecord { id: string; gregorianDate: string; timezone: string; panchangamProfileId?: string; calendarTradition?: string; vara?: string; masa?: string; paksha?: string; tithi?: string; tithiStartLocal?: string; tithiEndLocal?: string; nakshatra?: string; nakshatraStartLocal?: string; nakshatraEndLocal?: string; yoga?: string; karana?: string; isAmavasya: boolean; sourceLabel?: string; sourceVersion: string; sourceRevision?: string; sunriseLocal?: string; sunsetLocal?: string; panchangamDayStartLocal?: string; panchangamDayEndLocal?: string; sourceWarningJSON?: string; boundaryAuditJSON?: string; rahuKalamJSON?: string; yamagandamJSON?: string; gulikaKalamJSON?: string; durmuhurthamJSON?: string; varjyamJSON?: string; abhijitJSON?: string; verified: boolean; recordState?: string; version: number; }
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

export async function seedLocalFixtures(db: VadhiyarDatabase, role: Role): Promise<void> {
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
  await db.panchangamDates.clear();
  await db.clients.bulkPut(role === "ASSISTANT" ? [{ id: "client-1", displayName: "Fictional Srinivasan Family", locality: "Whitefield", version: 1 }] : [
    { id: "client-1", displayName: "Fictional Srinivasan Family", locality: "Whitefield", version: 1 },
    { id: "client-2", displayName: "Fictional Narayan Family", locality: "Varthur", version: 1 },
  ]);
  await db.clientDetails.bulkPut(role === "ASSISTANT" ? [{ id: "contact-1", clientId: "client-1", contactType: "PHONE", contactValue: "+91 90000 00001", label: "Primary", isPrimary: true, whatsAppEnabled: true, version: 1 }] : [
    { id: "contact-1", clientId: "client-1", contactType: "PHONE", contactValue: "+91 90000 00001", label: "Primary", isPrimary: true, whatsAppEnabled: true, version: 1 },
    { id: "contact-1-email", clientId: "client-1", contactType: "EMAIL", contactValue: "fictional.srinivasan@example.test", label: "Email", isPrimary: false, whatsAppEnabled: false, version: 1 },
    { id: "contact-2", clientId: "client-2", contactType: "PHONE", contactValue: "+91 90000 00002", label: "Primary", isPrimary: true, whatsAppEnabled: false, version: 1 },
  ]);
  await db.clientImportantDates.clear();
  await db.clientImportantDates.put({ id: "important-date-1", clientId: "client-1", label: "Fictional anniversary", dateMode: "GREGORIAN_ANNUAL", gregorianMonth: 8, gregorianDay: 15, notes: "Fictional fixture date.", recordState: "ACTIVE", version: 1 });
  await db.panchangamDates.put({ id: "panchangam-fixture-1", gregorianDate: fixtureDate, timezone: "Asia/Kolkata", panchangamProfileId: "vakya-thanjavur", calendarTradition: "VAKYA", vara: "Fictional Vara", masa: "Fictional Masa", paksha: "SHUKLA", tithi: "Fictional Tithi", tithiStartLocal: `${fixtureDate}T00:00:00+05:30`, tithiEndLocal: `${fixtureDate}T23:59:00+05:30`, nakshatra: "Fictional Nakshatra", yoga: "Fictional Yoga", karana: "Fictional Karana", isAmavasya: false, sourceLabel: "Vakya Panchangam (fictional local fixture)", sourceVersion: "fixture-vakya-v1", sourceRevision: "fictional-fixture-revision", sunriseLocal: "06:02", sunsetLocal: "18:48", rahuKalamJSON: JSON.stringify({ startLocal: "16:21", endLocal: "17:56", source: "fictional-source", evidenceStatus: "SOURCE_AUDITED" }), yamagandamJSON: JSON.stringify({ startLocal: "11:40", endLocal: "13:15", source: "fictional-source", evidenceStatus: "SOURCE_AUDITED" }), gulikaKalamJSON: JSON.stringify({ startLocal: "14:00", endLocal: "15:35", source: "fictional-source", evidenceStatus: "SOURCE_AUDITED" }), verified: true, recordState: "ACTIVE", version: 1 });
  await db.events.bulkPut(role === "ASSISTANT" ? [{ id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Fictional Srinivasan Family", clientId: "client-1", location: "Whitefield", mapsUrl: "https://maps.example.test/fictional-whitefield", startDateTimeUtc: fixtureStart, endDateTimeUtc: fixtureEnd, timezone: "Asia/Kolkata", requirements: "Fictional requirements.", assistantVisibleNotes: "Fictional visible note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "CONFIRMED", readinessStatus: "READY", lastOperationalCalculatedAt: fixtureCalculatedAt, version: 1 }] : [
    { id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Fictional Srinivasan Family", clientId: "client-1", location: "Whitefield", mapsUrl: "https://maps.example.test/fictional-whitefield", startDateTimeUtc: fixtureStart, endDateTimeUtc: fixtureEnd, timezone: "Asia/Kolkata", requirements: "Fictional requirements.", assistantVisibleNotes: "Fictional visible note.", internalNotes: "Fictional internal note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "CONFIRMED", readinessStatus: "READY", lastOperationalCalculatedAt: fixtureCalculatedAt, version: 1 },
    { id: "fixture-2", time: "10:30", title: "Upanayanam", client: "Fictional Narayan Family", clientId: "client-2", location: "Varthur", mapsUrl: "https://maps.example.test/fictional-varthur", startDateTimeUtc: secondFixtureStart, endDateTimeUtc: secondFixtureEnd, timezone: "Asia/Kolkata", requirements: "Fictional requirements.", assistantVisibleNotes: "Fictional visible note.", internalNotes: "Fictional internal note.", coverageRequired: true, lifecycleStatus: "CONFIRMED", clientConfirmationStatus: "CONFIRMED", coverageStatus: "PENDING", readinessStatus: "AT_RISK", reason: "Assistant confirmation is pending.", lastOperationalCalculatedAt: secondFixtureCalculatedAt, version: 1 },
  ]);
  await db.colleagues.clear();
  await db.colleagues.put({ id: "colleague-ramesh", displayName: "Fictional Ramesh", roleDescription: "Assistant purohit", area: "Whitefield", recordState: "ACTIVE", version: 1 });
  await db.colleagueDetails.clear();
  await db.colleagueDetails.put({ id: "colleague-contact-1", colleagueId: "colleague-ramesh", contactType: "PHONE", contactValue: "+91 90000 00003", isPrimary: true, whatsAppEnabled: true, version: 1 });
  await db.eventTypes.put({ id: "event-type-homam", name: "Fictional Homam", defaultDurationMinutes: 60, defaultRequirements: "Fictional ritual requirements.", recordState: "ACTIVE", sortOrder: 1, version: 1 });
  await db.assignments.put({ id: "assignment-1", eventId: "fixture-1", colleagueId: "colleague-ramesh", assignedRole: "ASSISTANT", assignmentStatus: "CONFIRMED", assistantNote: "Fictional fixture assignment.", version: 1 });
  if (role === "ADMIN") await db.assignments.put({ id: "assignment-2", eventId: "fixture-2", colleagueId: "colleague-ramesh", assignedRole: "ASSISTANT", assignmentStatus: "PENDING", assistantNote: "Awaiting fictional assistant confirmation.", version: 1 });
  await db.tasks.put(role === "ADMIN"
    ? { id: "task-1", title: "Confirm fictional client details", status: "WAITING", relatedEntityType: "EVENT", relatedEntityId: "fixture-2", isBlocking: true, waitingOn: "client confirmation", version: 1 }
    : { id: "task-2", title: "Review fictional ceremony note", status: "OPEN", relatedEntityType: "EVENT", relatedEntityId: "fixture-1", assignedUserId: "fixture-assistant", isBlocking: false, version: 1 });
  if (role === "ADMIN") await db.intakeRequests.bulkPut([
    { id: "intake-1", requestType: "NEW_CLIENT", submitterName: "Fictional Form Submitter", clientName: "Fictional Intake Family", requestedDate: "2026-08-15", intakeStatus: "NEW", notes: "Fictional quarantined request.", version: 1 },
    { id: "intake-2", requestType: "UPDATE_REQUEST", submitterName: "Fictional Correction Submitter", clientName: "Fictional Correction Request", intakeStatus: "IN_REVIEW", notes: "Fictional request to confirm corrected details.", version: 1 },
  ]);
  await db.detectedConflicts.clear();
  if (role === "ADMIN") await db.detectedConflicts.put({ id: "conflict-1", eventId: "fixture-2", conflictType: "TIME_BUFFER", severity: "WARNING", reasonCode: "TIME_BUFFER", reason: "Fictional travel buffer requires review.", suggestedAction: "Review the assignment schedule.", status: "OPEN", version: 1 });
  await db.calendarQueue.clear();
  if (role === "ADMIN") await db.calendarQueue.put({ id: "calendar-queue-1", eventId: "fixture-2", operation: "CREATE", status: "FAILED", attemptCount: 1, lastErrorCode: "CALENDAR_NOT_CONFIGURED", lastErrorMessage: "Fictional Calendar setup is not configured.", version: 1 });
  await db.eventSeries.clear();
  if (role === "ADMIN") await db.eventSeries.put({ id: "series-1", clientId: "client-1", title: "Fictional Amavasya observance", health: "WARNING", healthReason: "Curated source coverage ends before the required horizon.", lastGeneratedAt: new Date().toISOString(), lastCalculatedAt: new Date().toISOString(), version: 2 });
  await db.syncState.put({ id: "current", cursor: 0, environment: "local", subject: "fixture-user", datasetGeneration: "fixture", lastSyncAt: new Date().toISOString() });
}
