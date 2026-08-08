import type { Table } from "dexie";
import type { VadhiyarDatabase } from "../db/database";
import type { BootstrapPayload, DeltaChange, DeltaPage, SyncEntity, SyncRecord } from "./types";

const projectionEntities: SyncEntity[] = ["clients", "clientDetails", "clientImportantDates", "panchangamDates", "colleagues", "colleagueDetails", "events", "eventDetails", "eventSeries", "assignments", "tasks", "eventTypes", "detectedConflicts", "intakeRequests", "calendarQueue", "users"];

export class CursorResetRequired extends Error {
  constructor() { super("CURSOR_RESET_REQUIRED"); this.name = "CursorResetRequired"; }
}

export class StaleDeltaPage extends Error {
  constructor() { super("STALE_DELTA_PAGE"); this.name = "StaleDeltaPage"; }
}

function tables(db: VadhiyarDatabase): Array<Table<unknown, string>> {
  return projectionEntities.map((entity) => db.table(entity) as Table<unknown, string>);
}

function entityTable(db: VadhiyarDatabase, entity: SyncEntity): Table<unknown, string> {
  return db.table(entity) as Table<unknown, string>;
}

function recordPayload(change: DeltaChange): Record<string, unknown> {
  if (!change.payload || typeof change.payload !== "object" || Array.isArray(change.payload)) throw new Error(`invalid UPSERT payload for ${change.entityType}`);
  const payload = { ...(change.payload as Record<string, unknown>) };
  if (payload.id !== change.entityId) payload.id = change.entityId;
  return payload;
}

function recordVersion(value: unknown): number | undefined {
  const version = typeof value === "number" ? value : typeof value === "string" && value.trim() ? Number(value) : undefined;
  return version !== undefined && Number.isFinite(version) ? version : undefined;
}

function incomingVersion(change: DeltaChange, payload?: Record<string, unknown>): number | undefined {
  return recordVersion(change.recordVersion) ?? recordVersion(payload?.version);
}

async function writeChange(db: VadhiyarDatabase, change: DeltaChange): Promise<void> {
  const table = entityTable(db, change.entityType);
  const current = await table.get(change.entityId) as Record<string, unknown> | undefined;
  if (change.operation === "UPSERT") {
    const payload = recordPayload(change);
    const currentVersion = recordVersion(current?.version);
    const nextVersion = incomingVersion(change, payload);
    if (currentVersion !== undefined && nextVersion !== undefined && nextVersion < currentVersion) return;
    await table.put(payload);
    return;
  }
  if (change.operation === "DELETE" || change.operation === "REVOKE") {
    const currentVersion = recordVersion(current?.version);
    const nextVersion = incomingVersion(change);
    if (currentVersion !== undefined && nextVersion !== undefined && nextVersion < currentVersion) return;
    await table.delete(change.entityId);
    return;
  }
  throw new CursorResetRequired();
}

export async function applyDelta(db: VadhiyarDatabase, page: DeltaPage): Promise<void> {
  if (page.resetRequired || page.changes.some((change) => change.operation === "RESET")) throw new CursorResetRequired();
  const writableTables = [...tables(db), db.syncState as unknown as Table<unknown, string>];
  await db.transaction("rw", writableTables, async () => {
    const current = await db.syncState.get("current");
    if (current && current.datasetGeneration !== page.datasetGeneration) throw new CursorResetRequired();
    if (current && page.cursor < current.cursor) throw new StaleDeltaPage();
    for (const change of page.changes) await writeChange(db, change);
    await db.syncState.put({ id: "current", cursor: page.cursor, environment: current?.environment ?? "unknown", subject: current?.subject ?? "unknown", datasetGeneration: page.datasetGeneration, lastSyncAt: new Date().toISOString() });
  });
}

export async function applyBootstrap(db: VadhiyarDatabase, payload: BootstrapPayload, identity: { environment: string; subject: string }): Promise<void> {
  const writableTables = [...tables(db), db.syncState as unknown as Table<unknown, string>];
  await db.transaction("rw", writableTables, async () => {
    for (const table of tables(db)) await table.clear();
    for (const entity of projectionEntities) {
      const records = payload.records[entity] as Array<SyncRecord[typeof entity]> | undefined;
      if (records?.length) await entityTable(db, entity).bulkPut(records);
    }
    await db.syncState.put({ id: "current", cursor: payload.cursor, environment: identity.environment, subject: identity.subject, datasetGeneration: payload.datasetGeneration, lastSyncAt: new Date().toISOString() });
  });
}
