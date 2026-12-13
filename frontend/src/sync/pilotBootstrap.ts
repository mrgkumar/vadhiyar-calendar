/* global JsonWebKey */

import type { VadhiyarDatabase } from '../db/database'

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
  assignments?: Array<Record<string, unknown>>
  tasks?: Array<Record<string, unknown>>
  eventSeries?: Array<Record<string, unknown>>
}

export interface PilotCacheIdentity {
  environment: string
  googleSubject: string
  accountEmail: string
}

function versionOf(record: Record<string, unknown>): number | undefined {
  return typeof record.version === 'number' ? record.version : undefined
}

function validateProjection(projection: PilotProjection, identity: PilotCacheIdentity): void {
  if (!projection.workspaceId || !projection.datasetGeneration) throw new Error('PROJECTION_METADATA_INVALID')
  if (projection.recipient.trim().toLowerCase() !== identity.accountEmail.trim().toLowerCase()) throw new Error('PROJECTION_RECIPIENT_MISMATCH')
  if (!Number.isInteger(projection.authorizationVersion)) throw new Error('PROJECTION_AUTHORIZATION_VERSION_INVALID')
  if ((projection.events ?? []).some((event) => 'internalNotes' in event || 'requestHistory' in event)) throw new Error('PROJECTION_MASTER_FIELD_PRESENT')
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
  const tables = [db.clients, db.events, db.assignments, db.tasks]
  await db.transaction(
    'rw', db.clients, db.events, db.assignments, db.tasks, db.syncState,
    async () => {
    if (replace) for (const table of tables) await table.clear()
    await putIfNewer(db, 'clients', projection.clients ?? [], replace)
    await putIfNewer(db, 'clientDetails', projection.clientDetails ?? [], replace)
    await putIfNewer(db, 'colleagues', projection.colleagues ?? [], replace)
    await putIfNewer(db, 'events', projection.events ?? [], replace)
    await putIfNewer(db, 'assignments', projection.assignments ?? [], replace)
    await putIfNewer(db, 'tasks', projection.tasks ?? [], replace)
    await db.syncState.put({ id: 'current', cursor: 0, environment: identity.environment, subject: identity.googleSubject, datasetGeneration: projection.datasetGeneration, lastSyncAt: new Date().toISOString() })
    },
  )
}
