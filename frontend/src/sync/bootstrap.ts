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

function generationRegistryKey(environment: string, googleSubject: string): string {
  return `vadhiyar-cache-generation:${environment}:${googleSubject}`;
}

function readRegisteredGeneration(environment: string, googleSubject: string): string | undefined {
  try {
    return globalThis.localStorage?.getItem(generationRegistryKey(environment, googleSubject)) ?? undefined;
  } catch {
    return undefined;
  }
}

function writeRegisteredGeneration(environment: string, googleSubject: string, generation: string): void {
  try {
    globalThis.localStorage?.setItem(generationRegistryKey(environment, googleSubject), generation);
  } catch {
    // Cache correctness does not depend on localStorage being available.
  }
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
  const previousGeneration = readRegisteredGeneration(environment, user.googleSubject);
  try {
    const payload = await transport.fetchBootstrap();
    const previous = previousGeneration && previousGeneration !== "bootstrap"
      ? new VadhiyarDatabase({ environment, googleSubject: user.googleSubject, datasetGeneration: previousGeneration })
      : undefined;
    const pending = [
      ...(await provisional.pendingMutations.toArray()),
      ...(previous ? await previous.pendingMutations.toArray() : []),
    ];
    const db = new VadhiyarDatabase({ environment, googleSubject: user.googleSubject, datasetGeneration: payload.datasetGeneration });
    await applyBootstrap(db, payload, { environment, subject: user.googleSubject });
    const existingIds = new Set((await db.pendingMutations.toArray()).map((record) => record.requestId));
    await db.pendingMutations.bulkPut(pending.filter((record) => !existingIds.has(record.requestId)));
    await provisional.delete();
    if (previous && previous.name !== db.name) await previous.delete();
    writeRegisteredGeneration(environment, user.googleSubject, payload.datasetGeneration);
    return { db, environment, datasetGeneration: payload.datasetGeneration };
  } catch (error) {
    await provisional.delete();
    throw error;
  }
}
