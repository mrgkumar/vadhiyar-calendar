// @vitest-environment node
import { expect, it } from 'vitest'
import { createPilotKey } from '../domain/pilotEncryption'
import { isPilotAuthorizationFailure, isProjectionUsable, lockPilotCache, publishAssistantProjection } from './pilotProjection'
import 'fake-indexeddb/auto'
import { VadhiyarDatabase } from '../db/database'

class Store {
  value: unknown
  async create(_name: string, value: unknown): Promise<{ id: string }> { this.value = value; return { id: 'projection-1' } }
  async read(): Promise<unknown> { return this.value }
  async write(_id: string, value: unknown): Promise<void> { this.value = value }
}

const master = {
  datasetGeneration: 'generation-2', events: [{ id: 'event-1', title: 'Demo completed ceremony', lifecycleStatus: 'COMPLETED', version: 4 }],
  assignments: [{ id: 'assignment-1', eventId: 'event-1', assistantId: 'assistant-1', assignmentStatus: 'CONFIRMED', version: 2 }],
  tasks: [{ id: 'task-1', relatedEntityType: 'ASSIGNMENT', relatedEntityId: 'assignment-1', title: 'Demo task', version: 1 }],
}

it('publishes only the assistant projection with expiry and authorization metadata', async () => {
  const store = new Store()
  const requestPublicKeyJwk = { kty: 'RSA', n: 'demo', e: 'AQAB' }
  const result = await publishAssistantProjection(store, await createPilotKey(), 'workspace', 'projection-1', master, { assistantId: 'assistant-1', email: 'assistant@example.test', authorizationVersion: 3, expiresAt: '2027-01-01T00:00:00Z', requestPublicKeyJwk })
  expect(result.datasetGeneration).toBe('generation-2')
  expect(result.events).toHaveLength(1)
  expect(result.events[0].lifecycleStatus).toBe('COMPLETED')
  expect(result).not.toHaveProperty('internalNotes')
  expect(result.requestPublicKeyJwk).toEqual(requestPublicKeyJwk)
})

it('allowlists assistant fields and excludes internal and future master fields', async () => {
  const store = new Store()
  const result = await publishAssistantProjection(store, await createPilotKey(), 'workspace', 'projection-1', {
    ...master,
    events: [{ ...master.events[0], internalNotes: 'secret', requestHistory: ['secret'], futureAdminField: 'secret' }],
    assignments: [{ ...master.assignments[0], internalNotes: 'secret', futureAdminField: 'secret' }],
    tasks: [{ ...master.tasks[0], internalNotes: 'secret', futureAdminField: 'secret' }],
  }, { assistantId: 'assistant-1', email: 'assistant@example.test', authorizationVersion: 3, expiresAt: '2027-01-01T00:00:00Z' })
  expect(result.events[0]).toEqual(expect.objectContaining({ id: 'event-1', title: 'Demo completed ceremony' }))
  expect(result.events[0]).not.toHaveProperty('internalNotes')
  expect(result.events[0]).not.toHaveProperty('requestHistory')
  expect(result.events[0]).not.toHaveProperty('futureAdminField')
  expect(result.assignments[0]).not.toHaveProperty('internalNotes')
  expect(result.tasks[0]).not.toHaveProperty('futureAdminField')
})

it('rejects expired, revoked, and authorization-mismatched projections', () => {
  const metadata = { expiresAt: '2026-01-01T00:00:00Z', authorizationVersion: 2, revoked: false }
  expect(isProjectionUsable(metadata, new Date('2026-01-02T00:00:00Z'), 2)).toBe(false)
  expect(isProjectionUsable({ ...metadata, expiresAt: '2027-01-01T00:00:00Z', revoked: true }, new Date('2026-01-02T00:00:00Z'), 2)).toBe(false)
  expect(isProjectionUsable({ ...metadata, expiresAt: '2027-01-01T00:00:00Z' }, new Date('2026-01-02T00:00:00Z'), 3)).toBe(false)
})

it('classifies authorization failures as cache-lock conditions', () => {
  expect(isPilotAuthorizationFailure(new Error('PROJECTION_EXPIRED_OR_REVOKED'))).toBe(true)
  expect(isPilotAuthorizationFailure(new Error('PROJECTION_AUTHORIZATION_VERSION_INVALID'))).toBe(true)
  expect(isPilotAuthorizationFailure(new Error('PROJECTION_RECIPIENT_MISMATCH'))).toBe(true)
  expect(isPilotAuthorizationFailure(new Error('PILOT_PASSPHRASE_TOO_SHORT'))).toBe(false)
})

it('locks the local pilot cache when authorization is revoked', async () => {
  const db = new VadhiyarDatabase({ environment: 'test', googleSubject: 'assistant', datasetGeneration: 'pilot' })
  await db.events.put({ id: 'event-1', time: '06:30', title: 'Demo', client: 'Demo', location: 'Demo', lifecycleStatus: 'CONFIRMED', readinessStatus: 'READY', version: 1 })
  await lockPilotCache(db)
  expect(await db.events.count()).toBe(0)
  expect(await db.syncState.get('current')).toBeUndefined()
  await db.delete()
})
