// @vitest-environment node
import 'fake-indexeddb/auto'
import { expect, it } from 'vitest'
import { VadhiyarDatabase } from '../db/database'
import { createAdminRequestKeyPair } from '../domain/pilotKeys'
import { PilotWriteOutcomeUnknownError, requestKeyFingerprint, type PilotMutationRequest } from '../domain/pilotRequests'
import { enqueuePilotRequest, flushPilotRequest } from './pilotRequestOutbox'

const request: PilotMutationRequest = { requestId: 'request-1', workspaceId: 'workspace', assistantId: 'assistant', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z' }

class Store {
  value: unknown
  constructor(keyFingerprint: string) { this.value = { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: keyFingerprint, writerMode: 'SINGLE_ASSISTANT', requests: [] } }
  async read(): Promise<unknown> { return this.value }
  async write(_fileId: string, value: unknown): Promise<void> { this.value = value }
  async create(): Promise<{ id: string }> { return { id: 'unused' } }
}

it('persists an offline pilot request and reloads it from Dexie', async () => {
  const db = new VadhiyarDatabase({ environment: 'test', googleSubject: 'assistant', datasetGeneration: 'pilot' })
  await enqueuePilotRequest(db, request)
  expect(await db.pendingMutations.get('request-1')).toMatchObject({ requestId: 'request-1', entityType: 'assignments', status: 'PENDING' })
  await db.close()
})

it('does not report success when the request write outcome is unknown', async () => {
  const keys = await createAdminRequestKeyPair()
  const store = new Store(requestKeyFingerprint(keys.publicKeyJwk))
  store.write = async () => { throw new PilotWriteOutcomeUnknownError() }
  await expect(flushPilotRequest(store, keys.publicKeyJwk, request, 'request-file')).resolves.toBe('WRITE_OUTCOME_UNKNOWN')
})

it('submits an encrypted request and returns retry for a write failure', async () => {
  const keys = await createAdminRequestKeyPair()
  const store = new Store(requestKeyFingerprint(keys.publicKeyJwk))
  await expect(flushPilotRequest(store, keys.publicKeyJwk, request, 'request-file')).resolves.toBe('SUBMITTED')
  expect(await flushPilotRequest(store, keys.publicKeyJwk, request, 'request-file')).toBe('SUBMITTED')
  const failing = { create: store.create.bind(store), read: store.read.bind(store), write: async () => { throw new TypeError('offline') } }
  await expect(flushPilotRequest(failing, keys.publicKeyJwk, { ...request, requestId: 'request-2' }, 'request-file')).resolves.toBe('RETRY')
})
