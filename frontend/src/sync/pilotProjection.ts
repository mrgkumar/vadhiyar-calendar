import { encryptPilotData, type PilotEnvelope } from '../domain/pilotEncryption'
import type { PilotFileStore } from '../domain/pilotWorkspace'
import type { VadhiyarDatabase } from '../db/database'

export interface PilotMembership {
  assistantId: string
  email: string
  authorizationVersion: number
  expiresAt: string
  active?: boolean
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
  events: Array<Record<string, unknown>>
  assignments: Array<Record<string, unknown>>
  tasks: Array<Record<string, unknown>>
}

export function isProjectionUsable(metadata: PilotProjectionMetadata, now: Date, authorizationVersion: number): boolean {
  return !metadata.revoked && metadata.authorizationVersion === authorizationVersion && new Date(metadata.expiresAt).getTime() > now.getTime()
}

export async function lockPilotCache(db: VadhiyarDatabase): Promise<void> {
  await db.transaction('rw', db.clients, db.events, db.assignments, db.tasks, db.syncState, async () => {
    await db.clients.clear()
    await db.events.clear()
    await db.assignments.clear()
    await db.tasks.clear()
    await db.syncState.delete('current')
  })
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
    authorizationVersion: membership.authorizationVersion, expiresAt: membership.expiresAt,
    events: master.events.filter((event) => eventIds.has(event.id)), assignments,
    tasks: master.tasks.filter((task) => typeof task.relatedEntityId === 'string' && assignmentIds.has(task.relatedEntityId)),
  }
  const envelope = await encryptPilotData(projectionKey, workspaceId, 'assistant-projection', projection)
  await store.write(fileId, envelope as PilotEnvelope)
  return projection
}
/* global CryptoKey */

