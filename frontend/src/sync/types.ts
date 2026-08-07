import type { EventSummary } from "../domain/enums";
import type { AssignmentRecord } from "../db/database";
import type { VadhiyarDatabase } from "../db/database";

export const SYNC_OPERATIONS = ["UPSERT", "DELETE", "REVOKE", "RESET"] as const;
export type SyncOperation = (typeof SYNC_OPERATIONS)[number];

export type SyncEntity = "clients" | "clientDetails" | "colleagues" | "events" | "eventDetails" | "eventSeries" | "assignments" | "tasks" | "eventTypes" | "detectedConflicts";

export type SyncRecord = {
  clients: { id: string; displayName?: string; familyName?: string; version: number };
  clientDetails: { id: string; clientId: string; contactType: "PHONE" | "EMAIL"; contactValue: string; label?: string; isPrimary: boolean; whatsAppEnabled: boolean; version: number };
  colleagues: { id: string; displayName: string };
  events: EventSummary;
  eventDetails: { id: string; version: number; [key: string]: unknown };
  eventSeries: { id: string; title: string; health: string };
  assignments: AssignmentRecord;
  tasks: { id: string; title: string; status: string };
  eventTypes: { id: string; name: string };
  detectedConflicts: { id: string; eventId: string; reason: string };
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
