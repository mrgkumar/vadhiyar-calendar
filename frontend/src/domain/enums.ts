import contractEnums from "../../../contracts/enums.json";

export const ROLES = contractEnums.roles;
export type Role = (typeof ROLES)[number];
export const RECORD_STATES = contractEnums.recordStates;
export type RecordState = (typeof RECORD_STATES)[number];
export const LIFECYCLE_STATUSES = contractEnums.eventLifecycleStatuses;
export type LifecycleStatus = (typeof LIFECYCLE_STATUSES)[number];
export const CLIENT_CONFIRMATION_STATUSES = contractEnums.clientConfirmationStatuses;
export type ClientConfirmationStatus = (typeof CLIENT_CONFIRMATION_STATUSES)[number];
export const ASSIGNMENT_STATUSES = contractEnums.assignmentStatuses;
export type AssignmentStatus = (typeof ASSIGNMENT_STATUSES)[number];
export const COVERAGE_STATUSES = contractEnums.assistantCoverageStatuses;
export type CoverageStatus = (typeof COVERAGE_STATUSES)[number];
export const READINESS_STATUSES = contractEnums.eventReadinessStatuses;
export type ReadinessStatus = (typeof READINESS_STATUSES)[number];
export const TASK_STATUSES = contractEnums.taskStatuses;
export type TaskStatus = (typeof TASK_STATUSES)[number];
export const TASK_RELATED_ENTITY_TYPES = contractEnums.taskRelatedEntityTypes;
export type TaskRelatedEntityType = (typeof TASK_RELATED_ENTITY_TYPES)[number];
export const OPERATIONAL_CONFLICT_TYPES = contractEnums.operationalConflictTypes;
export type OperationalConflictType = (typeof OPERATIONAL_CONFLICT_TYPES)[number];
export const OPERATIONAL_CONFLICT_SEVERITIES = contractEnums.operationalConflictSeverities;
export type OperationalConflictSeverity = (typeof OPERATIONAL_CONFLICT_SEVERITIES)[number];
export const RECURRENCE_MODES = contractEnums.recurrenceModes;
export type RecurrenceMode = (typeof RECURRENCE_MODES)[number];
export const OCCURRENCE_SOURCES = contractEnums.occurrenceSources;
export type OccurrenceSource = (typeof OCCURRENCE_SOURCES)[number];
export const SYNC_OPERATIONS = contractEnums.syncOperations;
export type SyncOperation = (typeof SYNC_OPERATIONS)[number];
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
export const CONTACT_TYPES = contractEnums.contactTypes;
export type ContactType = (typeof CONTACT_TYPES)[number];
export const IMPORTANT_DATE_MODES = contractEnums.importantDateModes;
export type ImportantDateMode = (typeof IMPORTANT_DATE_MODES)[number];
export const INTAKE_STATUSES = contractEnums.intakeStatuses;
export type IntakeStatus = (typeof INTAKE_STATUSES)[number];
export const INTAKE_REQUEST_TYPES = contractEnums.intakeRequestTypes;
export type IntakeRequestType = (typeof INTAKE_REQUEST_TYPES)[number];
export const PAKSHA_VALUES = contractEnums.pakshaValues;
export type Paksha = (typeof PAKSHA_VALUES)[number];

export interface ReadinessReason {
  code: string;
  explanation: string;
}

export interface EventSummary {
  id: string; time: string; title: string; client: string; location: string;
  clientId?: string; mapsUrl?: string;
  eventTypeId?: string; startDateTimeUtc?: string; endDateTimeUtc?: string; timezone?: string;
  locationPending?: boolean; requirements?: string; assistantVisibleNotes?: string;
  internalNotes?: string; calendarProjectionRequired?: boolean;
  coverageRequired?: boolean;
  lifecycleStatus: LifecycleStatus; clientConfirmationStatus?: (typeof CLIENT_CONFIRMATION_STATUSES)[number]; coverageStatus?: (typeof COVERAGE_STATUSES)[number]; readinessStatus: ReadinessStatus; readinessReasons?: ReadinessReason[]; reason?: string; lastOperationalCalculatedAt?: string; version: number;
}
