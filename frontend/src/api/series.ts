import { z } from "zod";

const previewSchema = z.object({
  series_id: z.string(),
  current_version: z.number(),
  fingerprint: z.string(),
  additions: z.array(z.string()),
  removals: z.array(z.string()),
  preserved_overrides: z.array(z.string()),
  health_status: z.string(),
  health_reason: z.string(),
  requires_approval: z.boolean(),
});

export type SeriesReconciliationPreview = z.infer<typeof previewSchema>;
const panchangamImportSchema = z.object({ preview: z.boolean(), received: z.number(), accepted: z.number(), written: z.number(), warnings: z.array(z.string()) });
export type PanchangamImportResult = z.infer<typeof panchangamImportSchema>;
type FetchLike = typeof fetch;

export async function previewSeriesReconciliation(apiOrigin: string, seriesId: string, patch: Record<string, unknown>, fetcher: FetchLike = fetch): Promise<SeriesReconciliationPreview> {
  const response = await fetcher(`${apiOrigin.replace(/\/$/, "")}/api/v1/event-series/${encodeURIComponent(seriesId)}/reconciliation-preview`, {
    method: "POST", credentials: "include", headers: { Accept: "application/json", "Content-Type": "application/json" }, body: JSON.stringify({ patch }),
  });
  if (!response.ok) throw new Error("RECURRENCE_PREVIEW_FAILED");
  return previewSchema.parse(await response.json());
}

export async function importPanchangam(apiOrigin: string, records: unknown[], apply: boolean, fetcher: FetchLike = fetch): Promise<PanchangamImportResult> {
  const csrf = readCookie("vadhiyar_csrf");
  if (!csrf) throw new Error("CSRF_TOKEN_MISSING");
  const response = await fetcher(`${apiOrigin.replace(/\/$/, "")}/api/v1/panchangam/import`, {
    method: "POST", credentials: "include", headers: { Accept: "application/json", "Content-Type": "application/json", "Idempotency-Key": globalThis.crypto?.randomUUID?.() ?? `panchangam-import-${Date.now()}`, "X-CSRF-Token": csrf },
    body: JSON.stringify({ apply, records }),
  });
  if (!response.ok) throw new Error(`PANCHANGAM_IMPORT_FAILED:${response.status}`);
  return panchangamImportSchema.parse(await response.json());
}

function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const prefix = `${encodeURIComponent(name)}=`;
  return document.cookie.split(";").map((item) => item.trim()).find((item) => item.startsWith(prefix))?.slice(prefix.length);
}
