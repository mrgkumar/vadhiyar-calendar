// @vitest-environment node
import { expect, it } from 'vitest'
import { createAdminRequestKeyPair, decryptRequestAsAdmin } from './pilotKeys'
import { appendPilotRequest, readPilotRequests, requestKeyFingerprint, validateRequestChannelMetadata, type PilotMutationRequest } from './pilotRequests'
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
  await files.create('requests', { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: requestKeyFingerprint(keyPair.publicKeyJwk), writerMode: 'SINGLE_ASSISTANT', requests: [] })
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
  await files.create('requests', { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: requestKeyFingerprint(keyPair.publicKeyJwk), writerMode: 'SINGLE_ASSISTANT', requests: [] })
  const request: PilotMutationRequest = { requestId: 'request-2', workspaceId: 'other-workspace', assistantId: 'other-assistant', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z' }
  await expect(appendPilotRequest(files, keyPair.publicKeyJwk, 'workspace', 'requests', request)).rejects.toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
  await expect(readPilotRequests(files, keyPair.privateKey, 'workspace', 'requests', { assistantId: 'other-assistant', recipient: 'other@example.test', requestKeyFingerprint: requestKeyFingerprint(keyPair.publicKeyJwk) })).rejects.toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
})

it('validates Drive request-channel metadata before the file is used', () => {
  const keyFingerprint = 'public-key-binding'
  const metadata = { purpose: 'assistant-requests', workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test', requestKeyFingerprint: keyFingerprint, writerMode: 'SINGLE_ASSISTANT' }
  const binding = { workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant@example.test', requestKeyFingerprint: keyFingerprint }
  expect(() => validateRequestChannelMetadata(metadata, binding)).not.toThrow()
  expect(() => validateRequestChannelMetadata({ ...metadata, workspaceId: 'other' }, binding)).toThrow('REQUEST_CHANNEL_METADATA_INVALID')
  expect(() => validateRequestChannelMetadata({ ...metadata, assistantId: 'other' }, binding)).toThrow('REQUEST_CHANNEL_BINDING_MISMATCH')
  expect(() => validateRequestChannelMetadata({ ...metadata, requestKeyFingerprint: 'other-key' }, binding)).toThrow('REQUEST_KEY_BINDING_MISMATCH')
})

it('rejects a tampered outer request id instead of approving decrypted content', async () => {
  const keyPair = await createAdminRequestKeyPair()
  const files = new MemoryFiles()
  const request: PilotMutationRequest = { requestId: 'request-inner', workspaceId: 'workspace', assistantId: 'assistant', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-01-01T00:00:00Z' }
  await files.create('requests', { version: 1, workspaceId: 'workspace', assistantId: 'assistant', recipient: 'assistant', requestKeyFingerprint: requestKeyFingerprint(keyPair.publicKeyJwk), writerMode: 'SINGLE_ASSISTANT', requests: [] })
  await appendPilotRequest(files, keyPair.publicKeyJwk, 'workspace', 'requests', request)
  const stored = await files.read('requests') as { requests: Array<{ requestId: string }> }
  stored.requests[0].requestId = 'request-outer'
  await files.write('requests', stored as unknown as PilotEnvelope)
  await expect(readPilotRequests(files, keyPair.privateKey, 'workspace', 'requests')).rejects.toThrow('REQUEST_IDENTITY_MISMATCH')
})
