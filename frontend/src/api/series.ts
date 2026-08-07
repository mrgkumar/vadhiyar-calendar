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
type FetchLike = typeof fetch;

export async function previewSeriesReconciliation(apiOrigin: string, seriesId: string, patch: Record<string, unknown>, fetcher: FetchLike = fetch): Promise<SeriesReconciliationPreview> {
  const response = await fetcher(`${apiOrigin.replace(/\/$/, "")}/api/v1/event-series/${encodeURIComponent(seriesId)}/reconciliation-preview`, {
    method: "POST", credentials: "include", headers: { Accept: "application/json", "Content-Type": "application/json" }, body: JSON.stringify({ patch }),
  });
  if (!response.ok) throw new Error("RECURRENCE_PREVIEW_FAILED");
  return previewSchema.parse(await response.json());
}
