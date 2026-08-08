import type { EventSummary } from "../domain/enums";
import type { AssignmentRecord, CalendarQueueRecord, ClientImportantDateRecord, ColleagueContactRecord, ColleagueRecord, ConflictRecord, EventSeriesRecord, EventTypeRecord, PanchangamDateRecord, TaskRecord, UserRecord } from "../db/database";
import type { VadhiyarDatabase } from "../db/database";

export const SYNC_OPERATIONS = ["UPSERT", "DELETE", "REVOKE", "RESET"] as const;
export type SyncOperation = (typeof SYNC_OPERATIONS)[number];

export type SyncEntity = "clients" | "clientDetails" | "clientImportantDates" | "panchangamDates" | "colleagues" | "colleagueDetails" | "events" | "eventDetails" | "eventSeries" | "assignments" | "tasks" | "eventTypes" | "detectedConflicts" | "intakeRequests" | "calendarQueue" | "users";

export type SyncRecord = {
  clients: { id: string; displayName?: string; familyName?: string; version: number };
  clientDetails: { id: string; clientId: string; contactType: "PHONE" | "EMAIL"; contactValue: string; label?: string; isPrimary: boolean; whatsAppEnabled: boolean; version: number };
  clientImportantDates: ClientImportantDateRecord;
  panchangamDates: PanchangamDateRecord;
  colleagues: ColleagueRecord;
  colleagueDetails: ColleagueContactRecord;
  events: EventSummary;
  eventDetails: { id: string; version: number; [key: string]: unknown };
  eventSeries: EventSeriesRecord;
  assignments: AssignmentRecord;
  tasks: TaskRecord;
  eventTypes: EventTypeRecord;
  detectedConflicts: ConflictRecord;
  intakeRequests: { id: string; requestType: string; submitterName?: string; clientName?: string; requestedDate?: string; requestedTime?: string; intakeStatus: string; notes?: string; version: number };
  calendarQueue: CalendarQueueRecord;
  users: UserRecord;
};

export interface DeltaChange {
  operation: SyncOperation;
  entityType: SyncEntity;
  entityId: string;
  recordVersion?: number;
  detailVersion?: number;
  payload?: unknown;
}

export interface DeltaPage {
  cursor: number;
  datasetGeneration: string;
  changes: DeltaChange[];
  hasMore?: boolean;
  resetRequired?: boolean;
}

export type BootstrapRecords = Partial<{ [K in SyncEntity]: Array<SyncRecord[K]> }>;

export interface BootstrapPayload {
  cursor: number;
  datasetGeneration: string;
  records: BootstrapRecords;
}

export interface SyncTransport {
  fetchDelta(cursor: number, limit: number): Promise<DeltaPage>;
  fetchBootstrap(): Promise<BootstrapPayload>;
}

export type Database = VadhiyarDatabase;
