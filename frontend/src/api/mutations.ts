import type { DeltaChange, SyncEntity, SyncTransport } from "../sync/types";
import { MutationError, type MutationRequest, type MutationResponse, type MutationTransport } from "../sync/outbox";

type FetchLike = typeof fetch;
type CursorReader = () => Promise<number>;

const routeByEntity: Partial<Record<SyncEntity, string>> = {
  clients: "/clients",
  colleagues: "/colleagues",
  events: "/events",
  eventSeries: "/event-series",
  eventTypes: "/event-types",
  assignments: "/assignments",
  tasks: "/tasks",
  intakeRequests: "/intake-requests",
  detectedConflicts: "/conflicts",
  calendarQueue: "/calendar/queue",
  colleagueDetails: "/colleagues",
  clientImportantDates: "/clients",
  clientDetails: "/clients",
  users: "/users",
};

const responseIdByEntity: Partial<Record<SyncEntity, string>> = {
  clients: "client_id",
  colleagues: "colleague_id",
  events: "event_id",
  eventSeries: "series_id",
  eventTypes: "event_type_id",
  assignments: "assignment_id",
  tasks: "task_id",
  intakeRequests: "intake_request_id",
  detectedConflicts: "conflict_id",
  colleagueDetails: "contact_id",
  clientImportantDates: "important_date_id",
  clientDetails: "contact_id",
  users: "user_id",
};

/**
 * Sends the existing REST mutation and then consumes the authoritative delta
 * produced by that mutation. This avoids treating a domain mutation response
 * as canonical cached state and works with server-generated IDs on CREATE.
 */
export class HttpMutationTransport implements MutationTransport {
  constructor(
    private readonly apiOrigin: string,
    private readonly sync: SyncTransport,
    private readonly cursorReader: CursorReader,
    private readonly fetcher: FetchLike = fetch,
  ) {}

  async send(request: MutationRequest & { idempotencyKey: string }): Promise<MutationResponse> {
    const route = routeByEntity[request.entityType];
    if (!route) throw new MutationError("UNSUPPORTED_MUTATION_ENTITY");
    const startCursor = await this.cursorReader();
    const intakeReview = request.entityType === "intakeRequests" && request.operation === "UPDATE";
    const calendarRetry = request.entityType === "calendarQueue" && request.operation === "UPDATE";
    const seriesReconcile = request.entityType === "eventSeries" && request.operation === "UPDATE" && request.payload && typeof request.payload === "object" && "previewFingerprint" in request.payload;
    const seriesGenerate = request.entityType === "eventSeries" && request.operation === "UPDATE" && request.payload && typeof request.payload === "object" && (request.payload as Record<string, unknown>).generate === true;
    if (request.entityType === "eventSeries" && request.operation === "UPDATE" && !seriesReconcile && !seriesGenerate) {
      throw new MutationError("SERIES_RECONCILIATION_REQUIRED");
    }
    const colleagueContactCreate = request.entityType === "colleagueDetails" && request.operation === "CREATE";
    const colleagueContactMutation = request.entityType === "colleagueDetails";
    const importantDateCreate = request.entityType === "clientImportantDates" && request.operation === "CREATE";
    const importantDateMutation = request.entityType === "clientImportantDates";
    const clientContactCreate = request.entityType === "clientDetails" && request.operation === "CREATE";
    const clientContactMutation = request.entityType === "clientDetails";
    const method = intakeReview || calendarRetry || seriesReconcile || seriesGenerate || colleagueContactCreate || importantDateCreate || clientContactCreate || request.operation === "CREATE" ? "POST" : request.operation === "UPDATE" ? "PATCH" : "DELETE";
    const colleagueId = colleagueContactCreate && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).colleagueId ?? "") : "";
    const existingColleagueId = colleagueContactMutation && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).colleagueId ?? "") : "";
    const clientId = importantDateCreate && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).clientId ?? "") : "";
    const existingImportantDateClientId = importantDateMutation && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).clientId ?? "") : "";
    const clientContactId = clientContactCreate && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).clientId ?? "") : "";
    const existingClientContactId = clientContactMutation && request.payload && typeof request.payload === "object" ? String((request.payload as Record<string, unknown>).clientId ?? "") : "";
    const path = intakeReview ? `${route}/${encodeURIComponent(request.entityId ?? "")}/review` : calendarRetry ? `${route}/${encodeURIComponent(request.entityId ?? "")}/retry` : seriesReconcile ? `${route}/${encodeURIComponent(request.entityId ?? "")}/reconcile` : seriesGenerate ? `${route}/${encodeURIComponent(request.entityId ?? "")}/generate` : colleagueContactCreate ? `${route}/${encodeURIComponent(colleagueId)}/contacts` : colleagueContactMutation ? `${route}/${encodeURIComponent(existingColleagueId)}/contacts/${encodeURIComponent(request.entityId ?? "")}` : importantDateCreate ? `${route}/${encodeURIComponent(clientId)}/important-dates` : importantDateMutation ? `${route}/${encodeURIComponent(existingImportantDateClientId)}/important-dates/${encodeURIComponent(request.entityId ?? "")}` : clientContactCreate ? `${route}/${encodeURIComponent(clientContactId)}/contacts` : clientContactMutation ? `${route}/${encodeURIComponent(existingClientContactId)}/contacts/${encodeURIComponent(request.entityId ?? "")}` : request.operation === "CREATE" || !request.entityId ? route : `${route}/${encodeURIComponent(request.entityId)}`;
    const csrf = readCookie("vadhiyar_csrf");
    if (!csrf) throw new MutationError("CSRF_TOKEN_MISSING", 403);
    const headers: Record<string, string> = {
      Accept: "application/json",
      "Idempotency-Key": request.idempotencyKey,
      "X-CSRF-Token": csrf,
    };
    if (request.baseVersion !== undefined) headers["If-Match-Version"] = String(request.baseVersion);
    if (method !== "DELETE") {
      headers["Content-Type"] = "application/json";
    }
    const response = await this.fetcher(this.url(path), {
      method,
      credentials: "include",
      headers,
      ...(method === "DELETE" ? {} : { body: JSON.stringify(request.payload ?? {}) }),
    });
    const responseBody = await readBody(response);
    if (!response.ok) {
      const detail = responseBody && typeof responseBody === "object" && "detail" in responseBody ? responseBody.detail : undefined;
      throw new MutationError(typeof detail === "string" ? detail : "MUTATION_FAILED", response.status);
    }

    const entityId = request.entityId ?? readResponseId(responseBody, request.entityType);
    if (!entityId) throw new MutationError("MUTATION_ID_MISSING");
    return this.findAuthoritativeChange(request.entityType, entityId, startCursor);
  }

  private async findAuthoritativeChange(entityType: SyncEntity, entityId: string, startCursor: number): Promise<MutationResponse> {
    let cursor = startCursor;
    const changes: DeltaChange[] = [];
    for (;;) {
      const page = await this.sync.fetchDelta(cursor, 500);
      changes.push(...page.changes);
      const change = changes.find((item) => item.entityType === entityType && item.entityId === entityId);
      if (change) return { cursor: page.cursor, datasetGeneration: page.datasetGeneration, change, changes: [...changes] };
      if (!page.hasMore) break;
      cursor = page.cursor;
    }
    throw new MutationError("MUTATION_DELTA_NOT_FOUND");
  }

  private url(path: string): string { return `${this.apiOrigin.replace(/\/$/, "")}/api/v1${path}`; }
}

export function createHttpMutationTransport(sync: SyncTransport, cursorReader: CursorReader): HttpMutationTransport {
  const origin = import.meta.env.VITE_API_ORIGIN;
  if (!origin) throw new Error("VITE_API_ORIGIN is required for mutation synchronization");
  return new HttpMutationTransport(origin, sync, cursorReader);
}

async function readBody(response: Response): Promise<unknown> {
  if (response.status === 204) return undefined;
  const text = await response.text();
  if (!text) return undefined;
  try { return JSON.parse(text) as unknown; } catch { return undefined; }
}

function readResponseId(body: unknown, entityType: SyncEntity): string | undefined {
  if (!body || typeof body !== "object" || Array.isArray(body)) return undefined;
  const key = responseIdByEntity[entityType];
  const id = key ? (body as Record<string, unknown>)[key] : undefined;
  return typeof id === "string" ? id : undefined;
}

function readCookie(name: string): string | undefined {
  const prefix = `${encodeURIComponent(name)}=`;
  return document.cookie.split(";").map((item) => item.trim()).find((item) => item.startsWith(prefix))?.slice(prefix.length);
}
