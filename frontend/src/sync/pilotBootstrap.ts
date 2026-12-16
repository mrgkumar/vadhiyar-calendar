/* global JsonWebKey */

import type { VadhiyarDatabase } from '../db/database'
import { allowlistAssistantAssignment, allowlistAssistantEvent, allowlistAssistantTask } from './pilotProjection'

export interface PilotProjection {
  workspaceId: string
  recipient: string
  datasetGeneration: string
  authorizationVersion: number
  requestPublicKeyJwk?: JsonWebKey
  expiresAt?: string
  events?: Array<Record<string, unknown>>
  clients?: Array<Record<string, unknown>>
  clientDetails?: Array<Record<string, unknown>>
  colleagues?: Array<Record<string, unknown>>
  colleagueDetails?: Array<Record<string, unknown>>
  assignments?: Array<Record<string, unknown>>
  tasks?: Array<Record<string, unknown>>
  eventSeries?: Array<Record<string, unknown>>
}

export interface PilotCacheIdentity {
  environment: string
  googleSubject: string
  accountEmail: string
  now?: Date
}

function versionOf(record: Record<string, unknown>): number | undefined {
  return typeof record.version === 'number' ? record.version : undefined
}

function validateProjection(projection: PilotProjection, identity: PilotCacheIdentity): void {
  const arrays = [projection?.events, projection?.clients, projection?.clientDetails, projection?.colleagues, projection?.colleagueDetails, projection?.assignments, projection?.tasks, projection?.eventSeries]
  if (!projection || typeof projection.workspaceId !== 'string' || !projection.workspaceId || typeof projection.datasetGeneration !== 'string' || !projection.datasetGeneration || typeof projection.recipient !== 'string' || !projection.recipient || arrays.some((value) => value !== undefined && !Array.isArray(value))) throw new Error('PROJECTION_METADATA_INVALID')
  if (typeof identity.accountEmail !== 'string' || projection.recipient.trim().toLowerCase() !== identity.accountEmail.trim().toLowerCase()) throw new Error('PROJECTION_RECIPIENT_MISMATCH')
  if (!Number.isInteger(projection.authorizationVersion)) throw new Error('PROJECTION_AUTHORIZATION_VERSION_INVALID')
  if (projection.expiresAt && Date.parse(projection.expiresAt) <= (identity.now ?? new Date()).getTime()) throw new Error('PROJECTION_EXPIRED')
  if ((projection.events ?? []).some((event) => 'internalNotes' in event || 'requestHistory' in event)) throw new Error('PROJECTION_MASTER_FIELD_PRESENT')
}

const SIMPLE_FIELDS: Record<string, readonly string[]> = {
  clients: ['id', 'displayName', 'familyName', 'preferredLanguage', 'preferredContactMethod', 'addressLine', 'locality', 'city', 'postalCode', 'mapsUrl', 'panchangamRitualProfile', 'recordState', 'version'],
  clientDetails: ['id', 'clientId', 'contactType', 'contactValue', 'label', 'isPrimary', 'whatsAppEnabled', 'version'],
  colleagues: ['id', 'displayName', 'roleDescription', 'seniority', 'area', 'recordState', 'version'],
  colleagueDetails: ['id', 'colleagueId', 'contactType', 'contactValue', 'label', 'isPrimary', 'whatsAppEnabled', 'version'],
  eventSeries: ['id', 'clientId', 'title', 'health', 'healthReason', 'lastGeneratedAt', 'lastCalculatedAt', 'version'],
}

function sanitizeSimple(tableName: string, record: Record<string, unknown>): Record<string, unknown> {
  if (typeof record.id !== 'string' || !record.id) throw new Error(`PROJECTION_RECORD_ID_MISSING:${tableName}`)
  return Object.fromEntries((SIMPLE_FIELDS[tableName] ?? ['id', 'version']).filter((field) => record[field] !== undefined).map((field) => [field, record[field]]))
}

async function putIfNewer(db: VadhiyarDatabase, tableName: string, records: Array<Record<string, unknown>>, replace: boolean): Promise<void> {
  const table = db.table(tableName)
  for (const record of records) {
    if (typeof record.id !== 'string') throw new Error(`PROJECTION_RECORD_ID_MISSING:${tableName}`)
    if (!replace) {
      const current = await table.get(record.id) as Record<string, unknown> | undefined
      const currentVersion = current ? versionOf(current) : undefined
      const incomingVersion = versionOf(record)
      if (currentVersion !== undefined && incomingVersion !== undefined && incomingVersion < currentVersion) continue
    }
    await table.put(record)
  }
}

export async function bootstrapPilotProjection(
  db: VadhiyarDatabase,
  projection: PilotProjection,
  identity: PilotCacheIdentity,
): Promise<void> {
  validateProjection(projection, identity)
  const current = await db.syncState.get('current')
  const replace = current?.datasetGeneration !== projection.datasetGeneration
  const tables = [db.clients, db.clientDetails, db.colleagues, db.colleagueDetails, db.events, db.eventDetails, db.eventSeries, db.assignments, db.tasks]
  const transaction = db.transaction.bind(db) as unknown as (...args: unknown[]) => Promise<void>
  await transaction(
    'rw', db.clients, db.clientDetails, db.colleagues, db.colleagueDetails, db.events, db.eventDetails, db.eventSeries, db.assignments, db.tasks, db.syncState,
    async () => {
    if (replace) for (const table of tables) await table.clear()
    await putIfNewer(db, 'clients', (projection.clients ?? []).map((record) => sanitizeSimple('clients', record)), replace)
    await putIfNewer(db, 'clientDetails', (projection.clientDetails ?? []).map((record) => sanitizeSimple('clientDetails', record)), replace)
    await putIfNewer(db, 'colleagues', (projection.colleagues ?? []).map((record) => sanitizeSimple('colleagues', record)), replace)
    await putIfNewer(db, 'colleagueDetails', (projection.colleagueDetails ?? []).map((record) => sanitizeSimple('colleagueDetails', record)), replace)
    await putIfNewer(db, 'events', (projection.events ?? []).map(allowlistAssistantEvent), replace)
    await putIfNewer(db, 'assignments', (projection.assignments ?? []).map(allowlistAssistantAssignment), replace)
    await putIfNewer(db, 'tasks', (projection.tasks ?? []).map(allowlistAssistantTask), replace)
    await putIfNewer(db, 'eventSeries', (projection.eventSeries ?? []).map((record) => sanitizeSimple('eventSeries', record)), replace)
    await db.syncState.put({ id: 'current', cursor: 0, environment: identity.environment, subject: identity.googleSubject, datasetGeneration: projection.datasetGeneration, lastSyncAt: new Date().toISOString() })
    },
  )
}
