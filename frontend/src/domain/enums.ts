import contractEnums from "../../../contracts/enums.json";

export const ROLES = contractEnums.roles;
export type Role = (typeof ROLES)[number];
export const RECORD_STATES = contractEnums.recordStates;
export type RecordState = (typeof RECORD_STATES)[number];
export const LIFECYCLE_STATUSES = contractEnums.eventLifecycleStatuses;
export type LifecycleStatus = (typeof LIFECYCLE_STATUSES)[number];
export const CLIENT_CONFIRMATION_STATUSES = contractEnums.clientConfirmationStatuses;
export const ASSIGNMENT_STATUSES = contractEnums.assignmentStatuses;
export type AssignmentStatus = (typeof ASSIGNMENT_STATUSES)[number];
export const COVERAGE_STATUSES = contractEnums.assistantCoverageStatuses;
export const READINESS_STATUSES = contractEnums.eventReadinessStatuses;
export type ReadinessStatus = (typeof READINESS_STATUSES)[number];
export const TASK_STATUSES = contractEnums.taskStatuses;
export type TaskStatus = (typeof TASK_STATUSES)[number];
export const RECURRENCE_MODES = contractEnums.recurrenceModes;
export const SYNC_OPERATIONS = contractEnums.syncOperations;
export const CALENDAR_SYNC_STATUSES = contractEnums.calendarSyncStatuses;
export type CalendarSyncStatus = (typeof CALENDAR_SYNC_STATUSES)[number];
export const CALENDAR_QUEUE_OPERATIONS = contractEnums.calendarQueueOperations;
export type CalendarQueueOperation = (typeof CALENDAR_QUEUE_OPERATIONS)[number];
export const SERIES_HEALTH_STATUSES = contractEnums.seriesHealthStatuses;
export type SeriesHealthStatus = (typeof SERIES_HEALTH_STATUSES)[number];
export const OUTREACH_CHANNELS = contractEnums.outreachChannels;
export type OutreachChannel = (typeof OUTREACH_CHANNELS)[number];
export const OPERATIONAL_CONFLICT_STATUSES = contractEnums.operationalConflictStatuses;
export type OperationalConflictStatus = (typeof OPERATIONAL_CONFLICT_STATUSES)[number];

export interface EventSummary {
  id: string; time: string; title: string; client: string; location: string;
  clientId?: string; mapsUrl?: string;
  lifecycleStatus: LifecycleStatus; clientConfirmationStatus?: (typeof CLIENT_CONFIRMATION_STATUSES)[number]; coverageStatus?: (typeof COVERAGE_STATUSES)[number]; readinessStatus: ReadinessStatus; reason?: string; version: number;
}
