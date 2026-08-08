import type { ClientRecord, TaskRecord } from "../db/database";
import type { EventSummary } from "./enums";

/** Resolve display-only client labels without changing the authoritative event projection. */
export function enrichEventClientLabels(events: EventSummary[], clients: ClientRecord[]): EventSummary[] {
  const labels = new Map(clients.map((client) => [client.id, client.displayName.trim() || client.familyName?.trim() || client.id]));
  return events.map((event) => {
    const label = event.clientId ? labels.get(event.clientId) : undefined;
    return label ? { ...event, client: label } : event;
  });
}

/** Tasks shown in Command Center attention/review surfaces must still require work. */
export function isAttentionTask(task: Pick<TaskRecord, "status">): boolean {
  return task.status !== "DONE" && task.status !== "CANCELLED";
}
