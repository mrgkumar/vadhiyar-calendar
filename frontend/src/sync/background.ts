import { createHttpSyncTransport } from "../api/sync";
import type { VadhiyarDatabase } from "../db/database";
import { SyncClient } from "./client";
import type { SyncTransport } from "./types";

export type BackgroundSyncResult = { status: "SKIPPED" | "SYNCED" | "RESET_REQUIRED" | "FAILED"; error?: unknown };

/** Reconcile after cached rendering; this function never blocks the initial screen. */
export async function reconcileInBackground(db: VadhiyarDatabase, transport?: SyncTransport): Promise<BackgroundSyncResult> {
  let activeTransport = transport;
  if (!activeTransport && !import.meta.env.VITE_API_ORIGIN) return { status: "SKIPPED" };
  try {
    activeTransport ??= createHttpSyncTransport();
    const result = await new SyncClient(db, activeTransport).reconcile();
    return result.resetRequired ? { status: "RESET_REQUIRED" } : { status: "SYNCED" };
  } catch (error) {
    return { status: "FAILED", error };
  }
}
