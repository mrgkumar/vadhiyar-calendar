import { OUTREACH_CHANNELS } from "../domain/enums";

type FetchLike = typeof fetch;
export type OutreachChannel = (typeof OUTREACH_CHANNELS)[number];

export async function recordOutreachLaunch(apiOrigin: string, input: { entityType: "EVENT" | "CLIENT" | "ASSIGNMENT"; entityId: string; channel: OutreachChannel; context?: Record<string, unknown> }, fetcher: FetchLike = fetch): Promise<void> {
  const csrf = readCookie("vadhiyar_csrf");
  if (!csrf) throw new Error("CSRF_TOKEN_MISSING");
  const response = await fetcher(`${apiOrigin.replace(/\/$/, "")}/api/v1/outreach`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json", "Idempotency-Key": globalThis.crypto?.randomUUID?.() ?? `outreach-${Date.now()}`, "X-CSRF-Token": csrf },
    body: JSON.stringify(input),
  });
  if (!response.ok) throw new Error(`OUTREACH_LAUNCH_FAILED:${response.status}`);
}

function readCookie(name: string): string | undefined {
  const prefix = `${encodeURIComponent(name)}=`;
  return typeof document === "undefined" ? undefined : document.cookie.split(";").map((item) => item.trim()).find((item) => item.startsWith(prefix))?.slice(prefix.length);
}
