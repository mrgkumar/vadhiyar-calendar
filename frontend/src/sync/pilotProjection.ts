import { encryptPilotData, type PilotEnvelope } from '../domain/pilotEncryption'
import type { PilotFileStore } from '../domain/pilotWorkspace'
import type { VadhiyarDatabase } from '../db/database'

export interface PilotMembership {
  assistantId: string
  email: string
  authorizationVersion: number
  expiresAt: string
  active?: boolean
  requestPublicKeyJwk?: JsonWebKey
}

export interface PilotProjectionMaster {
  datasetGeneration: string
  events: Array<Record<string, unknown>>
  assignments: Array<Record<string, unknown>>
  tasks: Array<Record<string, unknown>>
}

export interface PilotProjectionMetadata {
  expiresAt: string
  authorizationVersion: number
  revoked: boolean
}

export interface AssistantProjection {
  version: 1
  workspaceId: string
  recipient: string
  datasetGeneration: string
  authorizationVersion: number
  expiresAt: string
  requestPublicKeyJwk?: JsonWebKey
  events: Array<Record<string, unknown>>
  assignments: Array<Record<string, unknown>>
  tasks: Array<Record<string, unknown>>
}

const EVENT_FIELDS = ['id', 'eventId', 'clientId', 'eventTypeId', 'title', 'startDateTimeUtc', 'endDateTimeUtc', 'timezone', 'time', 'location', 'locationPending', 'mapsUrl', 'lifecycleStatus', 'clientConfirmationStatus', 'requirements', 'assistantVisibleNotes', 'coverageRequired', 'coverageStatus', 'readinessStatus', 'reason', 'lastOperationalCalculatedAt', 'version'] as const
const ASSIGNMENT_FIELDS = ['id', 'eventId', 'colleagueId', 'assignedRole', 'assignmentStatus', 'assistantNote', 'version'] as const
const TASK_FIELDS = ['id', 'title', 'status', 'relatedEntityType', 'relatedEntityId', 'assignedUserId', 'isBlocking', 'waitingOn', 'note', 'version'] as const

function allowlistRecord(record: Record<string, unknown>, fields: readonly string[], label: string): Record<string, unknown> {
  if (typeof record.id !== 'string' || !record.id) throw new Error(`PROJECTION_RECORD_ID_MISSING:${label}`)
  return Object.fromEntries(fields.filter((field) => record[field] !== undefined).map((field) => [field, record[field]]))
}

export function allowlistAssistantEvent(record: Record<string, unknown>): Record<string, unknown> {
  return allowlistRecord(record, EVENT_FIELDS, 'events')
}

export function allowlistAssistantAssignment(record: Record<string, unknown>): Record<string, unknown> {
  return allowlistRecord(record, ASSIGNMENT_FIELDS, 'assignments')
}

export function allowlistAssistantTask(record: Record<string, unknown>): Record<string, unknown> {
  return allowlistRecord(record, TASK_FIELDS, 'tasks')
}

export function isProjectionUsable(metadata: PilotProjectionMetadata, now: Date, authorizationVersion: number): boolean {
  return !metadata.revoked && metadata.authorizationVersion === authorizationVersion && new Date(metadata.expiresAt).getTime() > now.getTime()
}

export async function lockPilotCache(db: VadhiyarDatabase): Promise<void> {
  const transaction = db.transaction.bind(db) as unknown as (...args: unknown[]) => Promise<void>
  await transaction('rw', db.clients, db.clientDetails, db.colleagues, db.colleagueDetails, db.events, db.eventDetails, db.eventSeries, db.assignments, db.tasks, db.syncState, async () => {
    await db.clients.clear()
    await db.clientDetails.clear()
    await db.colleagues.clear()
    await db.colleagueDetails.clear()
    await db.events.clear()
    await db.eventDetails.clear()
    await db.eventSeries.clear()
    await db.assignments.clear()
    await db.tasks.clear()
    await db.syncState.delete('current')
  })
}

export function isPilotAuthorizationFailure(error: unknown): boolean {
  const message = error instanceof Error ? error.message : String(error)
  return message.includes('EXPIRED') || message.includes('REVOKED') || message.includes('AUTHORIZATION_VERSION') || message.includes('PROJECTION_RECIPIENT_MISMATCH')
}

export async function publishAssistantProjection(
  store: PilotFileStore,
  projectionKey: CryptoKey,
  workspaceId: string,
  fileId: string,
  master: PilotProjectionMaster,
  membership: PilotMembership,
): Promise<AssistantProjection> {
  if (!membership.active && membership.active !== undefined) throw new Error('ASSISTANT_REVOKED')
  const assignments = master.assignments.filter((assignment) => assignment.assistantId === membership.assistantId)
  const assignmentIds = new Set(assignments.map((assignment) => assignment.id))
  const eventIds = new Set(assignments.map((assignment) => assignment.eventId))
  const projection = {
    version: 1 as const, workspaceId, recipient: membership.email, datasetGeneration: master.datasetGeneration,
    authorizationVersion: membership.authorizationVersion, expiresAt: membership.expiresAt, requestPublicKeyJwk: membership.requestPublicKeyJwk,
    events: master.events.filter((event) => eventIds.has(event.id)).map(allowlistAssistantEvent),
    assignments: assignments.map(allowlistAssistantAssignment),
    tasks: master.tasks.filter((task) => typeof task.relatedEntityId === 'string' && assignmentIds.has(task.relatedEntityId)).map(allowlistAssistantTask),
  }
  const envelope = await encryptPilotData(projectionKey, workspaceId, 'assistant-projection', projection)
  await store.write(fileId, envelope as PilotEnvelope)
  return projection
}
/* global CryptoKey, JsonWebKey */

