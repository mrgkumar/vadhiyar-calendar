// @vitest-environment node
import { expect, it } from 'vitest'
import { createAdminRequestKeyPair, decryptRequestAsAdmin } from './pilotKeys'
import { appendPilotRequest, readPilotRequests, validateRequestChannelMetadata, type PilotMutationRequest } from './pilotRequests'
import type { PilotEnvelope } from './pilotEncryption'
import type { PilotFileStore } from './pilotWorkspace'

class MemoryFiles implements PilotFileStore {
  private readonly files = new Map<string, unknown>()
  create(fileName: string, value: unknown): Promise<{ id: string }> { const id = fileName; this.files.set(id, value); return Promise.resolve({ id }) }
  read(fileId: string): Promise<unknown> { return Promise.resolve(this.files.get(fileId)) }
  write(fileId: string, value: PilotEnvelope): Promise<void> { this.files.set(fileId, value); return Promise.resolve() }
}

it('appends an idempotent encrypted assistant request', async () => {
  const keyPair = await createAdminRequestKeyPair()
  const files = new MemoryFiles()
  await files.create('requests', { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: 'demo', writerMode: 'SINGLE_ASSISTANT', requests: [] })
  const request: PilotMutationRequest = { requestId: 'request-1', workspaceId: 'workspace', assistantId: 'assistant', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z' }
  await appendPilotRequest(files, keyPair.publicKeyJwk, 'workspace', 'requests', request)
  await appendPilotRequest(files, keyPair.publicKeyJwk, 'workspace', 'requests', request)
  const requests = await readPilotRequests(files, keyPair.privateKey, 'workspace', 'requests')
  expect(requests).toEqual([request])
  const stored = (await files.read('requests')) as { requests: Array<{ envelope: PilotEnvelope & { wrappedKey: number[] } }> }
  expect(await decryptRequestAsAdmin(keyPair.privateKey, 'workspace', stored.requests[0].envelope)).toEqual(request)
})

it('rejects a request whose channel binding does not match the workspace or assistant', async () => {
  const keyPair = await createAdminRequestKeyPair()
  const files = new MemoryFiles()
  await files.create('requests', { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: 'demo', writerMode: 'SINGLE_ASSISTANT', requests: [] })
  const request: PilotMutationRequest = { requestId: 'request-2', workspaceId: 'other-workspace', assistantId: 'other-assistant', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z' }
  await expect(appendPilotRequest(files, keyPair.publicKeyJwk, 'workspace', 'requests', request)).rejects.toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
  await expect(readPilotRequests(files, keyPair.privateKey, 'workspace', 'requests', { assistantId: 'other-assistant', recipient: 'other@example.test' })).rejects.toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
})

it('validates Drive request-channel metadata before the file is used', () => {
  const metadata = { purpose: 'assistant-requests', workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test', writerMode: 'SINGLE_ASSISTANT' }
  expect(() => validateRequestChannelMetadata(metadata, { workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test' })).not.toThrow()
  expect(() => validateRequestChannelMetadata({ ...metadata, workspaceId: 'other' }, { workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test' })).toThrow('REQUEST_CHANNEL_METADATA_INVALID')
  expect(() => validateRequestChannelMetadata({ ...metadata, assistantId: 'other' }, { workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test' })).toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
})
