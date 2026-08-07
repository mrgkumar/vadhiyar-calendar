import { z } from "zod";

const resultSchema = z.object({
  source_id: z.string(), preview: z.boolean(), received: z.number(), accepted: z.number(), written: z.number(), warnings: z.array(z.string()),
});

export type IntakeImportResult = z.infer<typeof resultSchema>;

export class IntakeImportError extends Error {
  constructor(public readonly status: number, message: string) { super(message); this.name = "IntakeImportError"; }
}

export async function importIntake(origin: string, sourceId: string, records: unknown[], apply: boolean, fetcher: typeof fetch = fetch): Promise<IntakeImportResult> {
  const csrf = readCookie("vadhiyar_csrf");
  if (!csrf) throw new IntakeImportError(403, "CSRF_TOKEN_MISSING");
  const response = await fetcher(`${origin.replace(/\/$/, "")}/api/v1/intake-requests/import`, {
    method: "POST", credentials: "include", headers: { Accept: "application/json", "Content-Type": "application/json", "Idempotency-Key": globalThis.crypto?.randomUUID?.() ?? `intake-import-${Date.now()}`, "X-CSRF-Token": csrf },
    body: JSON.stringify({ sourceId, apply, records }),
  });
  if (!response.ok) throw new IntakeImportError(response.status, `INTAKE_IMPORT_FAILED_${response.status}`);
  return resultSchema.parse(await response.json());
}

function readCookie(name: string): string | undefined {
  const prefix = `${encodeURIComponent(name)}=`;
  return document.cookie.split(";").map((item) => item.trim()).find((item) => item.startsWith(prefix))?.slice(prefix.length);
}
