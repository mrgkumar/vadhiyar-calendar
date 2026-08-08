import type { CalendarQueueRecord, ClientRecord, ConflictRecord, EventSeriesRecord, IntakeRequestRecord, TaskRecord } from "../db/database";
import type { EventSummary } from "./enums";

export interface SuggestedAction {
  id: string;
  label: string;
  reason: string;
  href: string;
}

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

/** Resolved or dismissed operational risks remain history, not active attention. */
export function isActionableConflict(conflict: Pick<ConflictRecord, "status">): boolean {
  return conflict.status !== "RESOLVED" && conflict.status !== "DISMISSED";
}

/**
 * Build read-only recommendations from the authorized cache. A suggestion is
 * only a navigation target; accepting it is a separate user action handled by
 * the destination's existing mutation flow.
 */
export function buildSuggestedActions(input: {
  events: EventSummary[];
  tasks: TaskRecord[];
  conflicts: ConflictRecord[];
  series: EventSeriesRecord[];
  intakeRequests: IntakeRequestRecord[];
  calendarQueue: CalendarQueueRecord[];
  outboxNeedsReview: number;
}): SuggestedAction[] {
  const suggestions: SuggestedAction[] = [];
  for (const event of input.events.filter((item) => item.readinessStatus !== "READY")) {
    suggestions.push({
      id: `event-readiness-${event.id}`,
      label: `Review ${event.title}`,
      reason: event.reason ?? "Review the ceremony confirmation or readiness details.",
      href: `/events/${event.id}`,
    });
  }
  for (const task of input.tasks.filter(isAttentionTask)) {
    suggestions.push({
      id: `task-${task.id}`,
      label: `Review task: ${task.title}`,
      reason: task.waitingOn ? `Waiting for ${task.waitingOn}.` : "Task still requires follow-up.",
      href: `/tasks/${task.id}`,
    });
  }
  for (const conflict of input.conflicts.filter(isActionableConflict)) {
    suggestions.push({ id: `conflict-${conflict.id}`, label: `Review ${conflict.conflictType}`, reason: conflict.suggestedAction, href: `/events/${conflict.eventId}` });
  }
  for (const request of input.intakeRequests.filter((item) => item.intakeStatus === "NEW" || item.intakeStatus === "IN_REVIEW")) {
    suggestions.push({ id: `intake-${request.id}`, label: `Review intake: ${request.clientName ?? request.requestType}`, reason: "This quarantined request needs an explicit review decision.", href: `/intake/${request.id}` });
  }
  for (const item of input.series.filter((series) => series.health === "WARNING" || series.health === "ERROR")) {
    suggestions.push({ id: `series-${item.id}`, label: `Review series: ${item.title}`, reason: item.healthReason ?? "Series health requires review.", href: "/more" });
  }
  for (const item of input.calendarQueue.filter((queue) => queue.status !== "SYNCED" && queue.status !== "NOT_REQUIRED")) {
    suggestions.push({ id: `calendar-${item.id}`, label: "Review Calendar projection", reason: item.lastErrorMessage ?? item.lastErrorCode ?? "Calendar projection needs review.", href: "/more" });
  }
  if (input.outboxNeedsReview > 0) {
    suggestions.push({ id: "outbox-review", label: "Review offline changes", reason: `${input.outboxNeedsReview} queued change${input.outboxNeedsReview === 1 ? "" : "s"} need review before retry.`, href: "/more" });
  }
  return suggestions.slice(0, 8);
}
