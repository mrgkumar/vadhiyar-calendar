import type { PendingMutation, VadhiyarDatabase } from "../db/database";
import { applyDelta } from "./apply";
import type { DeltaChange, SyncEntity } from "./types";

export type MutationOperation = "CREATE" | "UPDATE" | "DELETE";

export interface MutationRequest {
  requestId: string;
  entityType: SyncEntity;
  entityId?: string;
  operation: MutationOperation;
  baseVersion?: number;
  payload: unknown;
}

export interface MutationResponse {
  cursor: number;
  datasetGeneration: string;
  change: DeltaChange;
  changes?: DeltaChange[];
}

export interface MutationTransport {
  send(request: MutationRequest & { idempotencyKey: string }): Promise<MutationResponse>;
}

export class IdempotencyMismatchError extends Error {
  constructor() { super("IDEMPOTENCY_MISMATCH"); this.name = "IdempotencyMismatchError"; }
}

export class MutationError extends Error {
  constructor(public readonly code: string, public readonly status?: number) { super(code); this.name = "MutationError"; }
}

function canonical(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  if (value && typeof value === "object") return `{${Object.entries(value as Record<string, unknown>).sort(([a], [b]) => a.localeCompare(b)).map(([key, item]) => `${JSON.stringify(key)}:${canonical(item)}`).join(",")}}`;
  return JSON.stringify(value);
}

function sameMutation(existing: PendingMutation, request: MutationRequest): boolean {
  return existing.entityType === request.entityType && existing.entityId === request.entityId && existing.operation === request.operation && existing.baseVersion === request.baseVersion && canonical(existing.payload) === canonical(request.payload);
}

function toRecord(request: MutationRequest): PendingMutation {
  return { ...request, createdAt: new Date().toISOString(), retryCount: 0, status: "PENDING" };
}

function toTransportRequest(record: PendingMutation): MutationRequest {
  return {
    requestId: record.requestId,
    entityType: record.entityType as SyncEntity,
    entityId: record.entityId,
    operation: record.operation as MutationOperation,
    baseVersion: record.baseVersion,
    payload: record.payload,
  };
}

function matchesOptimisticProjection(current: unknown, payload: unknown): boolean {
  if (!current || typeof current !== "object" || Array.isArray(current) || !payload || typeof payload !== "object" || Array.isArray(payload)) return false;
  return Object.entries(payload as Record<string, unknown>).every(([key, value]) => canonical((current as Record<string, unknown>)[key]) === canonical(value));
}

async function rollbackOptimisticMutation(db: VadhiyarDatabase, record: PendingMutation): Promise<void> {
  const entityId = record.entityId;
  if (!entityId || record.optimisticPrevious === undefined) return;
  const table = db.table(record.entityType);
  await db.transaction("rw", table, async () => {
    const current = await table.get(entityId) as unknown;
    if (record.operation === "DELETE") {
      if (current === undefined) {
        if (record.optimisticPrevious !== null) await table.put(record.optimisticPrevious as never);
      }
      return;
    }
    if (!matchesOptimisticProjection(current, record.payload)) return;
    if (record.optimisticPrevious === null) await table.delete(entityId);
    else await table.put(record.optimisticPrevious as never);
  });
}

export async function enqueueMutation(db: VadhiyarDatabase, request: MutationRequest, optimistic = false): Promise<PendingMutation> {
  if ((request.operation === "UPDATE" || request.operation === "DELETE") && (request.baseVersion === undefined || !request.entityId)) throw new MutationError("VERSION_AND_ID_REQUIRED");
  const existing = await db.pendingMutations.get(request.requestId);
  if (existing) {
    if (!sameMutation(existing, request)) throw new IdempotencyMismatchError();
    return existing;
  }
  const record = toRecord(request);
  const table = db.table(request.entityType);
  await db.transaction("rw", db.pendingMutations, table, async () => {
    if (optimistic && request.entityId) {
      const current = await table.get(request.entityId) as unknown;
      record.optimisticPrevious = current ?? null;
    }
    await db.pendingMutations.add(record);
    if (optimistic && request.entityId) {
      if (request.operation === "DELETE") await table.delete(request.entityId);
      else if (request.payload && typeof request.payload === "object" && !Array.isArray(request.payload)) {
        const current = await table.get(request.entityId) as Record<string, unknown> | undefined;
        await table.put({ ...(current ?? {}), ...(request.payload as Record<string, unknown>), id: request.entityId });
      }
    }
  });
  outboxCoordinatorFor(db).announce({ type: "MUTATION_ENQUEUED", requestId: request.requestId });
  return record;
}

export function isRetryable(error: unknown): boolean {
  if (error instanceof MutationError) return [429, 500, 502, 503, 504].includes(error.status ?? 0);
  return error instanceof TypeError;
}

export function retryDelayMs(retryCount: number, random = Math.random): number {
  const capped = Math.min(60_000, 1_000 * 2 ** Math.max(0, retryCount - 1));
  return Math.round(capped * (0.5 + random()));
}

export interface FlushSummary { succeeded: number; retried: number; needsReview: number; skipped: boolean; }

export interface OutboxSnapshot {
  pending: number;
  needsReview: number;
  scheduledRetry: number;
  needsReviewIds: string[];
}

export async function readOutboxSnapshot(db: VadhiyarDatabase): Promise<OutboxSnapshot> {
  const records = await db.pendingMutations.toArray();
  return {
    pending: records.filter((record) => record.status === "PENDING").length,
    needsReview: records.filter((record) => record.status === "NEEDS_REVIEW").length,
    scheduledRetry: records.filter((record) => record.status === "PENDING" && Boolean(record.nextAttemptAt)).length,
    needsReviewIds: records.filter((record) => record.status === "NEEDS_REVIEW").map((record) => record.requestId),
  };
}

export async function retryMutation(db: VadhiyarDatabase, requestId: string): Promise<void> {
  const record = await db.pendingMutations.get(requestId);
  if (!record) throw new MutationError("MUTATION_NOT_FOUND");
  await db.pendingMutations.put({ ...record, status: "PENDING", nextAttemptAt: undefined, lastError: undefined });
  outboxCoordinatorFor(db).announce({ type: "MUTATION_ENQUEUED", requestId });
}

const activeFlushes = new WeakSet<VadhiyarDatabase>();
const OUTBOX_LEASE_MS = 30_000;

function ownerId(): string {
  return globalThis.crypto?.randomUUID?.() ?? `outbox-${Date.now()}-${Math.random()}`;
}

async function acquireFlushLease(db: VadhiyarDatabase, owner: string, now: Date): Promise<boolean> {
  return db.transaction("rw", db.outboxLeases, async () => {
    const existing = await db.outboxLeases.get("flush");
    if (existing && existing.owner !== owner && new Date(existing.expiresAt).getTime() > now.getTime()) return false;
    await db.outboxLeases.put({ id: "flush", owner, expiresAt: new Date(now.getTime() + OUTBOX_LEASE_MS).toISOString() });
    return true;
  });
}

async function releaseFlushLease(db: VadhiyarDatabase, owner: string): Promise<void> {
  await db.transaction("rw", db.outboxLeases, async () => {
    const existing = await db.outboxLeases.get("flush");
    if (existing?.owner === owner) await db.outboxLeases.delete("flush");
  });
}

export async function flushOutbox(db: VadhiyarDatabase, transport: MutationTransport, now = new Date(), random = Math.random): Promise<FlushSummary> {
  if (activeFlushes.has(db)) return { succeeded: 0, retried: 0, needsReview: 0, skipped: true };
  const leaseOwner = ownerId();
  if (!await acquireFlushLease(db, leaseOwner, now)) return { succeeded: 0, retried: 0, needsReview: 0, skipped: true };
  activeFlushes.add(db);
  const summary: FlushSummary = { succeeded: 0, retried: 0, needsReview: 0, skipped: false };
  try {
    const records = (await db.pendingMutations.toArray()).filter((record) => record.status === "PENDING" && (!record.nextAttemptAt || new Date(record.nextAttemptAt) <= now)).sort((a, b) => a.createdAt.localeCompare(b.createdAt));
    for (const record of records) {
      const request = toTransportRequest(record);
      try {
        const response = await transport.send({ ...request, idempotencyKey: record.requestId });
        await applyDelta(db, { cursor: response.cursor, datasetGeneration: response.datasetGeneration, changes: response.changes ?? [response.change] });
        await db.pendingMutations.delete(record.requestId);
        summary.succeeded += 1;
      } catch (error) {
        const retry = isRetryable(error);
        if (retry) {
          await db.pendingMutations.put({ ...record, retryCount: record.retryCount + 1, nextAttemptAt: new Date(now.getTime() + retryDelayMs(record.retryCount + 1, random)).toISOString(), lastError: error instanceof Error ? error.message : "TRANSIENT_ERROR", status: "PENDING" });
          summary.retried += 1;
        } else {
          await rollbackOptimisticMutation(db, record);
          await db.pendingMutations.put({ ...record, lastError: error instanceof Error ? error.message : "MUTATION_FAILED", status: "NEEDS_REVIEW" });
          summary.needsReview += 1;
        }
      }
    }
    outboxCoordinatorFor(db).announce({ type: "OUTBOX_FLUSHED" });
    return summary;
  } finally {
    activeFlushes.delete(db);
    await releaseFlushLease(db, leaseOwner);
  }
}

export type OutboxSignal = { type: "MUTATION_ENQUEUED" | "OUTBOX_FLUSHED"; requestId?: string };

const coordinators = new WeakMap<VadhiyarDatabase, OutboxCoordinator>();

export function outboxCoordinatorFor(db: VadhiyarDatabase): OutboxCoordinator {
  const existing = coordinators.get(db);
  if (existing) return existing;
  const coordinator = new OutboxCoordinator(`vadhiyar-outbox:${db.name}`);
  coordinators.set(db, coordinator);
  return coordinator;
}

export class OutboxCoordinator {
  private readonly channel?: BroadcastChannel;
  constructor(name = "vadhiyar-outbox") { if (typeof BroadcastChannel !== "undefined") this.channel = new BroadcastChannel(name); }
  announce(signal: OutboxSignal): void { this.channel?.postMessage(signal); }
  subscribe(listener: (signal: OutboxSignal) => void): () => void { if (!this.channel) return () => undefined; const handler = (event: MessageEvent<OutboxSignal>) => listener(event.data); this.channel.addEventListener("message", handler); return () => this.channel?.removeEventListener("message", handler); }
  close(): void { this.channel?.close(); }
}
