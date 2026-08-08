import { describe, expect, it, vi } from "vitest";
import { startBackgroundSyncLifecycle, type SyncLifecycleHost } from "./lifecycle";

function makeHost(): { host: SyncLifecycleHost; online: () => void; visibility: () => void; tick: () => void; assertClean: () => void } {
  const listeners = new Map<string, () => void>();
  let intervalHandler: () => void = () => undefined;
  let cleared = false;
  const host: SyncLifecycleHost = {
    visibilityState: "visible",
    addEventListener: (type, listener) => { listeners.set(type, listener); },
    removeEventListener: (type) => { listeners.delete(type); },
    setInterval: (handler) => { intervalHandler = handler; return 7; },
    clearInterval: () => { cleared = true; },
  };
  return {
    host,
    online: () => listeners.get("online")?.(),
    visibility: () => listeners.get("visibilitychange")?.(),
    tick: () => intervalHandler(),
    assertClean: () => { expect(cleared).toBe(true); expect(listeners.size).toBe(0); },
  };
}

describe("background sync lifecycle", () => {
  it("triggers on online, visible, and interval events without overlapping runs", async () => {
    const fixture = makeHost();
    let release!: () => void;
    const run = vi.fn(() => new Promise<void>((resolve) => { release = resolve; }));
    const stop = startBackgroundSyncLifecycle(run, { host: fixture.host, intervalMs: 10 });
    fixture.online();
    fixture.tick();
    expect(run).toHaveBeenCalledTimes(1);
    release();
    await new Promise((resolve) => globalThis.setTimeout(resolve, 0));
    fixture.host.visibilityState = "hidden";
    fixture.visibility();
    fixture.tick();
    expect(run).toHaveBeenCalledTimes(1);
    fixture.host.visibilityState = "visible";
    fixture.visibility();
    expect(run).toHaveBeenCalledTimes(2);
    stop();
    fixture.online();
    expect(run).toHaveBeenCalledTimes(2);
    fixture.assertClean();
  });
});
