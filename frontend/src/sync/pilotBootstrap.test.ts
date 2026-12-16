// @vitest-environment node
import 'fake-indexeddb/auto'
import { expect, it } from 'vitest'
import { VadhiyarDatabase } from '../db/database'
import { bootstrapPilotProjection } from './pilotBootstrap'

const projection = {
  workspaceId: 'workspace-1', recipient: 'assistant@example.test', datasetGeneration: 'generation-1', authorizationVersion: 2,
  events: [{ id: 'event-1', time: '06:30', title: 'Demo Homam', client: 'Demo Family', location: 'Demo Area', lifecycleStatus: 'CONFIRMED', clientConfirmationStatus: 'CONFIRMED', coverageStatus: 'PENDING', readinessStatus: 'AT_RISK', reason: 'Demo assistant confirmation is pending.', version: 2 }],
  clients: [{ id: 'client-1', displayName: 'Demo Family', version: 1 }],
  assignments: [{ id: 'assignment-1', eventId: 'event-1', colleagueId: 'colleague-1', assignedRole: 'ASSISTANT', assignmentStatus: 'PENDING', version: 3 }],
  tasks: [{ id: 'task-1', title: 'Demo follow-up', status: 'WAITING', relatedEntityType: 'ASSIGNMENT', relatedEntityId: 'assignment-1', isBlocking: true, version: 1 }],
}

function db() { return new VadhiyarDatabase({ environment: 'test', googleSubject: 'assistant', datasetGeneration: 'pilot' }) }

it('bootstraps authorized projection data into Dexie without internal records', async () => {
  const database = db()
  await bootstrapPilotProjection(database, projection, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  expect(await database.events.get('event-1')).toMatchObject({ title: 'Demo Homam' })
  expect(await database.assignments.get('assignment-1')).toMatchObject({ version: 3 })
  expect(await database.tasks.get('task-1')).toBeDefined()
  expect(await database.syncState.get('current')).toMatchObject({ subject: 'assistant', datasetGeneration: 'generation-1' })
  expect((await database.events.get('event-1'))).not.toHaveProperty('internalNotes')
  await database.delete()
})

it('rejects a projection for another account and leaves the cache unchanged', async () => {
  const database = db()
  await expect(bootstrapPilotProjection(database, projection, { environment: 'test', googleSubject: 'assistant', accountEmail: 'other@example.test' })).rejects.toThrow('PROJECTION_RECIPIENT_MISMATCH')
  expect(await database.events.count()).toBe(0)
  await database.delete()
})

it('rejects an expired projection before opening a cache transaction', async () => {
  const database = db()
  await expect(bootstrapPilotProjection(database, { ...projection, expiresAt: '2026-12-14T11:00:00.000Z' }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test', now: new Date('2026-12-14T12:00:00.000Z') })).rejects.toThrow('PROJECTION_EXPIRED')
  expect(await database.events.count()).toBe(0)
  await database.delete()
})

it('rejects malformed projection metadata before touching the cache', async () => {
  const database = db()
  await expect(bootstrapPilotProjection(database, { ...projection, recipient: undefined as unknown as string }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })).rejects.toThrow('PROJECTION_METADATA_INVALID')
  await expect(bootstrapPilotProjection(database, { ...projection, events: 'invalid' as unknown as [] }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })).rejects.toThrow('PROJECTION_METADATA_INVALID')
  expect(await database.events.count()).toBe(0)
  await database.delete()
})

it('keeps newer cached records when a same-generation projection is stale', async () => {
  const database = db()
  await bootstrapPilotProjection(database, projection, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  await database.events.update('event-1', { title: 'Newer local record', version: 4 })
  await bootstrapPilotProjection(database, { ...projection, events: [{ ...projection.events[0], title: 'Older projection', version: 3 }] }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  expect(await database.events.get('event-1')).toMatchObject({ title: 'Newer local record', version: 4 })
  await database.delete()
})

it('stores only allowlisted projection fields and replaces every projection-owned store', async () => {
  const database = db()
  await database.clientDetails.put({ id: 'old-contact', clientId: 'old-client', contactType: 'PHONE', contactValue: 'old', isPrimary: true, whatsAppEnabled: false, version: 1 })
  await database.colleagues.put({ id: 'old-colleague', displayName: 'Old', version: 1 })
  await database.eventSeries.put({ id: 'old-series', title: 'Old', health: 'WARNING', version: 1 })
  await bootstrapPilotProjection(database, {
    ...projection,
    clients: [{ ...projection.clients[0], internalNotes: 'secret', futureField: 'secret' }],
    clientDetails: [{ id: 'new-contact', clientId: 'client-1', contactType: 'PHONE', contactValue: 'new', isPrimary: true, whatsAppEnabled: true, version: 1, futureField: 'secret' }],
    colleagues: [{ id: 'new-colleague', displayName: 'New', version: 1, internalNotes: 'secret' }],
    eventSeries: [{ id: 'new-series', title: 'New', health: 'HEALTHY', version: 1, futureField: 'secret' }],
  }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  expect(await database.clientDetails.get('old-contact')).toBeUndefined()
  expect(await database.colleagues.get('old-colleague')).toBeUndefined()
  expect(await database.eventSeries.get('old-series')).toBeUndefined()
  expect(await database.clients.get('client-1')).not.toHaveProperty('futureField')
  expect(await database.clientDetails.get('new-contact')).not.toHaveProperty('futureField')
  expect(await database.colleagues.get('new-colleague')).not.toHaveProperty('internalNotes')
  expect(await database.eventSeries.get('new-series')).not.toHaveProperty('futureField')
  await database.delete()
})
