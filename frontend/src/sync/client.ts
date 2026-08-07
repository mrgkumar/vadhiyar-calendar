import type { VadhiyarDatabase } from "../db/database";
import { applyBootstrap, applyDelta, CursorResetRequired } from "./apply";
import type { SyncTransport } from "./types";

export class SyncClient {
  constructor(private readonly db: VadhiyarDatabase, private readonly transport: SyncTransport, private readonly pageSize = 200) {}

  async bootstrap(identity: { environment: string; subject: string }): Promise<void> {
    await applyBootstrap(this.db, await this.transport.fetchBootstrap(), identity);
  }

  async reconcile(): Promise<{ resetRequired: boolean; cursor: number }> {
    const state = await this.db.syncState.get("current");
    if (!state) throw new Error("sync bootstrap required");
    try {
      const page = await this.transport.fetchDelta(state.cursor, this.pageSize);
      await applyDelta(this.db, page);
      if (page.hasMore) return this.reconcile();
      return { resetRequired: false, cursor: page.cursor };
    } catch (error) {
      if (error instanceof CursorResetRequired) return { resetRequired: true, cursor: state.cursor };
      throw error;
    }
  }
}
