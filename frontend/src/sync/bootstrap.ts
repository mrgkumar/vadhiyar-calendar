import type { CurrentUser } from "../api/auth";
import { createHttpSyncTransport } from "../api/sync";
import { VadhiyarDatabase } from "../db/database";
import { applyBootstrap } from "./apply";
import type { SyncTransport } from "./types";

export interface AuthenticatedCache {
  db: VadhiyarDatabase;
  environment: string;
  datasetGeneration: string;
}

/**
 * Bootstrap an authorized user's cache without ever rendering a full Sheets
 * read in the browser. Pending mutations are transferred across the provisional
 * to final dataset-partitioned database transition.
 */
export async function bootstrapAuthenticatedCache(
  user: CurrentUser,
  environment = import.meta.env.VITE_ENVIRONMENT || "production",
  transport: SyncTransport = createHttpSyncTransport(),
): Promise<AuthenticatedCache> {
  const provisional = new VadhiyarDatabase({ environment, googleSubject: user.googleSubject, datasetGeneration: "bootstrap" });
  try {
    const payload = await transport.fetchBootstrap();
    const pending = await provisional.pendingMutations.toArray();
    const db = new VadhiyarDatabase({ environment, googleSubject: user.googleSubject, datasetGeneration: payload.datasetGeneration });
    await applyBootstrap(db, payload, { environment, subject: user.googleSubject });
    const existingIds = new Set((await db.pendingMutations.toArray()).map((record) => record.requestId));
    await db.pendingMutations.bulkPut(pending.filter((record) => !existingIds.has(record.requestId)));
    await provisional.delete();
    return { db, environment, datasetGeneration: payload.datasetGeneration };
  } catch (error) {
    await provisional.delete();
    throw error;
  }
}
