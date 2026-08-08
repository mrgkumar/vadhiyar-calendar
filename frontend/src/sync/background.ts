import { createHttpSyncTransport } from "../api/sync";
import { HttpMutationTransport } from "../api/mutations";
import type { VadhiyarDatabase } from "../db/database";
import { SyncClient } from "./client";
import { flushOutbox, type FlushSummary, type MutationTransport } from "./outbox";
import type { SyncTransport } from "./types";

export type BackgroundSyncResult = { status: "SKIPPED" | "SYNCED" | "RESET_REQUIRED" | "FAILED"; error?: unknown; replacement?: VadhiyarDatabase };

/** Reconcile after cached rendering; this function never blocks the initial screen. */
export async function reconcileInBackground(
  db: VadhiyarDatabase,
  transport?: SyncTransport,
  replaceCache?: () => Promise<VadhiyarDatabase>,
): Promise<BackgroundSyncResult> {
  let activeTransport = transport;
  if (!activeTransport && !import.meta.env.VITE_API_ORIGIN) return { status: "SKIPPED" };
  try {
    activeTransport ??= createHttpSyncTransport();
    const client = new SyncClient(db, activeTransport);
    const result = await client.reconcile();
    if (result.resetRequired) {
      if (!replaceCache) return { status: "RESET_REQUIRED" };
      return { status: "SYNCED", replacement: await replaceCache() };
    }
    return { status: "SYNCED" };
  } catch (error) {
    return { status: "FAILED", error };
  }
}

export type BackgroundFlushResult = { status: "SKIPPED" | "FLUSHED" | "FAILED"; summary?: FlushSummary; error?: unknown };

/** Flush durable mutations only after the cached screen has been rendered. */
export async function flushOutboxInBackground(
  db: VadhiyarDatabase,
  transport?: MutationTransport,
  syncTransport?: SyncTransport,
): Promise<BackgroundFlushResult> {
  if (!transport && !import.meta.env.VITE_API_ORIGIN) return { status: "SKIPPED" };
  try {
    const activeTransport = transport ?? (() => {
      const activeSync = syncTransport ?? createHttpSyncTransport();
      return new HttpMutationTransport(
        import.meta.env.VITE_API_ORIGIN,
        activeSync,
        async () => (await db.syncState.get("current"))?.cursor ?? 0,
      );
    })();
    return { status: "FLUSHED", summary: await flushOutbox(db, activeTransport) };
  } catch (error) {
    return { status: "FAILED", error };
  }
}
