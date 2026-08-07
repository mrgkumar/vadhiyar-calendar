import Dexie, { type Table } from "dexie";
import type { EventSummary, Role } from "../domain/enums";

export interface ClientRecord { id: string; displayName: string; familyName?: string; locality?: string; version: number; }
export interface EventDetailRecord extends EventSummary { id: string; version: number; }
export type PendingMutationStatus = "PENDING" | "NEEDS_REVIEW";
export interface PendingMutation { requestId: string; entityType: string; entityId?: string; operation: string; baseVersion?: number; payload: unknown; createdAt: string; retryCount: number; nextAttemptAt?: string; lastError?: string; status: PendingMutationStatus; }
export interface SyncState { id: "current"; cursor: number; environment: string; subject: string; datasetGeneration: string; lastSyncAt?: string; }

export class VadhiyarDatabase extends Dexie {
  clients!: Table<ClientRecord, string>; clientDetails!: Table<ClientRecord, string>;
  colleagues!: Table<{ id: string; displayName: string }, string>;
  events!: Table<EventSummary, string>; eventDetails!: Table<EventDetailRecord, string>;
  eventSeries!: Table<{ id: string; title: string; health: string }, string>;
  assignments!: Table<{ id: string; eventId: string; status: string }, string>;
  tasks!: Table<{ id: string; title: string; status: string }, string>;
  eventTypes!: Table<{ id: string; name: string }, string>;
  detectedConflicts!: Table<{ id: string; eventId: string; reason: string }, string>;
  pendingMutations!: Table<PendingMutation, string>; syncState!: Table<SyncState, string>;

  constructor(identity: { environment: string; googleSubject: string; datasetGeneration: string }) {
    super(databaseName(identity));
    this.version(1).stores({
      clients: "id", clientDetails: "id", colleagues: "id", events: "id", eventDetails: "id",
      eventSeries: "id", assignments: "id, eventId", tasks: "id", eventTypes: "id",
      detectedConflicts: "id, eventId", pendingMutations: "requestId", syncState: "id",
    });
  }
}

export function databaseName(identity: { environment: string; googleSubject: string; datasetGeneration: string }): string {
  return `vadhiyar-${identity.environment}-${identity.googleSubject}-${identity.datasetGeneration}`;
}

export async function seedLocalFixtures(db: VadhiyarDatabase, role: Role): Promise<void> {
  await db.events.clear();
  await db.clients.clear();
  await db.clients.bulkPut(role === "ASSISTANT" ? [{ id: "client-1", displayName: "Fictional Srinivasan Family", locality: "Whitefield", version: 1 }] : [
    { id: "client-1", displayName: "Fictional Srinivasan Family", locality: "Whitefield", version: 1 },
    { id: "client-2", displayName: "Fictional Narayan Family", locality: "Varthur", version: 1 },
  ]);
  await db.events.bulkPut(role === "ASSISTANT" ? [{ id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Fictional Srinivasan Family", location: "Whitefield", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" }] : [
    { id: "fixture-1", time: "06:30", title: "Ganapathi Homam", client: "Fictional Srinivasan Family", location: "Whitefield", lifecycleStatus: "CONFIRMED", readinessStatus: "READY" },
    { id: "fixture-2", time: "10:30", title: "Upanayanam", client: "Fictional Narayan Family", location: "Varthur", lifecycleStatus: "CONFIRMED", readinessStatus: "AT_RISK", reason: "Assistant confirmation is pending." },
  ]);
  await db.syncState.put({ id: "current", cursor: 0, environment: "local", subject: "fixture-user", datasetGeneration: "fixture", lastSyncAt: new Date().toISOString() });
}
