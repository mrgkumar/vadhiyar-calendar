// @vitest-environment node
import 'fake-indexeddb/auto'
import { expect, it } from 'vitest'
import { VadhiyarDatabase } from '../db/database'
import { bootstrapPilotProjection } from './pilotBootstrap'

const projection = {
  workspaceId: 'workspace-1', recipient: 'assistant@example.test', datasetGeneration: 'generation-1', authorizationVersion: 2,
  events: [{ id: 'event-1', time: '06:30', title: 'Fictional Homam', client: 'Fictional Family', location: 'Fictional Area', lifecycleStatus: 'CONFIRMED', clientConfirmationStatus: 'CONFIRMED', coverageStatus: 'PENDING', readinessStatus: 'AT_RISK', reason: 'Fictional assistant confirmation is pending.', version: 2 }],
  clients: [{ id: 'client-1', displayName: 'Fictional Family', version: 1 }],
  assignments: [{ id: 'assignment-1', eventId: 'event-1', colleagueId: 'colleague-1', assignedRole: 'ASSISTANT', assignmentStatus: 'PENDING', version: 3 }],
  tasks: [{ id: 'task-1', title: 'Fictional follow-up', status: 'WAITING', relatedEntityType: 'ASSIGNMENT', relatedEntityId: 'assignment-1', isBlocking: true, version: 1 }],
}

function db() { return new VadhiyarDatabase({ environment: 'test', googleSubject: 'assistant', datasetGeneration: 'pilot' }) }

it('bootstraps authorized projection data into Dexie without internal records', async () => {
  const database = db()
  await bootstrapPilotProjection(database, projection, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  expect(await database.events.get('event-1')).toMatchObject({ title: 'Fictional Homam' })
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

it('keeps newer cached records when a same-generation projection is stale', async () => {
  const database = db()
  await bootstrapPilotProjection(database, projection, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  await database.events.update('event-1', { title: 'Newer local record', version: 4 })
  await bootstrapPilotProjection(database, { ...projection, events: [{ ...projection.events[0], title: 'Older projection', version: 3 }] }, { environment: 'test', googleSubject: 'assistant', accountEmail: 'assistant@example.test' })
  expect(await database.events.get('event-1')).toMatchObject({ title: 'Newer local record', version: 4 })
  await database.delete()
})
