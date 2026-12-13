import { z } from "zod";

const candidateSchema = z.object({
  observanceDate: z.string(),
  status: z.literal("SUGGESTED"),
  ritualType: z.string(),
  timeWindowStartLocal: z.string().nullable().optional(),
  timeWindowEndLocal: z.string().nullable().optional(),
  reasonCodes: z.array(z.string()),
  explanation: z.string(),
  warnings: z.array(z.string()),
  panchangamProfileId: z.string(),
  calendarTradition: z.string(),
  sourceLabel: z.string(),
  sourceVersion: z.string(),
  sourceRevision: z.string(),
  requiresExplicitAcceptance: z.literal(true),
});

const resultSchema = z.object({
  candidates: z.array(candidateSchema),
  unresolvedReasonCodes: z.array(z.string()),
  unresolvedExplanation: z.string(),
});

export type PanchangamCandidateRequest = {
  ritualType: string;
  requestedStart: string;
  requestedEnd: string;
  panchangamProfileId: string;
  eventTypeId?: string;
  requiredTithi?: string;
  requiredNakshatra?: string;
  requireAmavasya?: boolean;
  familyTradition?: string;
  priestAvailableStartLocal?: string;
  priestAvailableEndLocal?: string;
  travelBufferMinutes?: number;
};

export type PanchangamCandidateResult = z.infer<typeof resultSchema>;

export async function findPanchangamCandidates(apiOrigin: string, request: PanchangamCandidateRequest, fetcher: typeof fetch = fetch): Promise<PanchangamCandidateResult> {
  const response = await fetcher(`${apiOrigin.replace(/\/$/, "")}/api/v1/panchangam/candidates`, {
    method: "POST",
    credentials: "include",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  if (!response.ok) throw new Error(`PANCHANGAM_CANDIDATES_FAILED:${response.status}`);
  return resultSchema.parse(await response.json());
}
