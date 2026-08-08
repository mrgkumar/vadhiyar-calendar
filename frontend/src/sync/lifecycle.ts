export interface SyncLifecycleHost {
  visibilityState: "hidden" | "visible";
  addEventListener(type: "online" | "visibilitychange", listener: () => void): void;
  removeEventListener(type: "online" | "visibilitychange", listener: () => void): void;
  setInterval(handler: () => void, timeout: number): number;
  clearInterval(handle: number): void;
}

export interface BackgroundSyncLifecycleOptions {
  intervalMs?: number;
  host?: SyncLifecycleHost;
}

/** Reconcile an authorized cache on connectivity/visibility changes and periodically while open. */
export function startBackgroundSyncLifecycle(
  run: () => Promise<void>,
  options: BackgroundSyncLifecycleOptions = {},
): () => void {
  const host: SyncLifecycleHost = options.host ?? {
    get visibilityState() { return document.visibilityState === "visible" ? "visible" : "hidden"; },
    addEventListener: (type, listener) => window.addEventListener(type, listener),
    removeEventListener: (type, listener) => window.removeEventListener(type, listener),
    setInterval: (handler, timeout) => window.setInterval(handler, timeout),
    clearInterval: (handle) => window.clearInterval(handle),
  };
  const intervalMs = options.intervalMs ?? 60_000;
  let stopped = false;
  let running = false;
  const trigger = (): void => {
    if (stopped || running || host.visibilityState === "hidden") return;
    running = true;
    void run().catch(() => undefined).finally(() => { running = false; });
  };
  const onOnline = (): void => trigger();
  const onVisibilityChange = (): void => { if (host.visibilityState === "visible") trigger(); };
  host.addEventListener("online", onOnline);
  host.addEventListener("visibilitychange", onVisibilityChange);
  const interval = host.setInterval(trigger, intervalMs);
  return () => {
    stopped = true;
    host.removeEventListener("online", onOnline);
    host.removeEventListener("visibilitychange", onVisibilityChange);
    host.clearInterval(interval);
  };
}
