/* global CryptoKey, JsonWebKey */

import type { PilotFileStore } from './pilotWorkspace'
import { decryptRequestAsAdmin, encryptRequestForAdmin } from './pilotKeys'
import type { PilotEnvelope } from './pilotEncryption'

export interface PilotMutationRequest {
  requestId: string
  workspaceId: string
  assistantId: string
  assignmentId: string
  expectedVersion: number
  type: 'CONFIRM_ASSIGNMENT'
  createdAt: string
}

export interface PilotRequestFile {
  version: 1
  workspaceId: string
  assistantId: string
  recipient: string
  requestKeyFingerprint: string
  writerMode: 'SINGLE_ASSISTANT'
  requests: Array<{ requestId: string; envelope: PilotEnvelope & { wrappedKey: number[] } }>
}

export class PilotWriteOutcomeUnknownError extends Error {
  readonly code = 'WRITE_OUTCOME_UNKNOWN'
  constructor() { super('The request write may have reached Drive but its result was not observed.') }
}

export interface PilotRequestChannelBinding {
  workspaceId: string
  assistantId: string
  recipient: string
  requestKeyFingerprint: string
}

/**
 * Stable public-key binding for the pilot request channel. This is not a
 * secret and is intentionally stored in Drive metadata so both sides can
 * reject a channel created for a different request key before decrypting or
 * writing any request.
 */
export function requestKeyFingerprint(publicKeyJwk: JsonWebKey): string {
  const key = publicKeyJwk as Record<string, unknown>
  return JSON.stringify(Object.fromEntries(
    Object.keys(key).sort().map((name) => [name, key[name]]),
  ))
}

export function validateRequestChannelMetadata(
  metadata: Record<string, string> | undefined,
  binding: Pick<PilotRequestChannelBinding, 'workspaceId' | 'assistantId' | 'recipient' | 'requestKeyFingerprint'>,
): void {
  if (!metadata || metadata.purpose !== 'assistant-requests' || metadata.workspaceId !== binding.workspaceId) {
    throw new Error('REQUEST_CHANNEL_METADATA_INVALID')
  }
  if (metadata.assistantId !== binding.assistantId || metadata.recipient?.trim().toLowerCase() !== binding.recipient.trim().toLowerCase()) {
    throw new Error('REQUEST_CHANNEL_BINDING_MISMATCH')
  }
  if (metadata.requestKeyFingerprint !== binding.requestKeyFingerprint) throw new Error('REQUEST_KEY_BINDING_MISMATCH')
  if (metadata.writerMode !== 'SINGLE_ASSISTANT') throw new Error('REQUEST_CHANNEL_WRITER_MODE_INVALID')
}

export async function appendPilotRequest(
  store: PilotFileStore,
  publicKeyJwk: JsonWebKey,
  workspaceId: string,
  fileId: string,
  request: PilotMutationRequest,
): Promise<void> {
  const current = await store.read(fileId) as PilotRequestFile
  if (!current || current.version !== 1 || !Array.isArray(current.requests) || !current.workspaceId || current.workspaceId !== workspaceId || current.assistantId !== request.assistantId) {
    throw new Error('REQUEST_CHANNEL_BINDING_MISMATCH')
  }
  if (current.requestKeyFingerprint !== requestKeyFingerprint(publicKeyJwk)) throw new Error('REQUEST_KEY_BINDING_MISMATCH')
  if (request.workspaceId !== current.workspaceId) throw new Error('REQUEST_WORKSPACE_MISMATCH')
  const requests = current.requests ?? []
  if (requests.some((item) => item.requestId === request.requestId)) return
  const envelope = await encryptRequestForAdmin(publicKeyJwk, request)
  await store.write(fileId, { ...current, version: 1, requests: [...requests, { requestId: request.requestId, envelope }] })
}

export async function readPilotRequests(
  store: PilotFileStore,
  privateKey: CryptoKey,
  workspaceId: string,
  fileId: string,
  binding?: Pick<PilotRequestChannelBinding, 'assistantId' | 'recipient' | 'requestKeyFingerprint'>,
): Promise<PilotMutationRequest[]> {
  const current = await store.read(fileId) as PilotRequestFile
  if (!current || current.version !== 1 || !Array.isArray(current.requests) || !current.workspaceId || current.workspaceId !== workspaceId) throw new Error('REQUEST_CHANNEL_METADATA_INVALID')
  if (binding && (current.assistantId !== binding.assistantId || current.recipient.trim().toLowerCase() !== binding.recipient.trim().toLowerCase())) {
    throw new Error('REQUEST_CHANNEL_BINDING_MISMATCH')
  }
  if (binding && current.requestKeyFingerprint !== binding.requestKeyFingerprint) throw new Error('REQUEST_KEY_BINDING_MISMATCH')
  const requests: PilotMutationRequest[] = []
  for (const item of current.requests ?? []) {
    if (!item || typeof item.requestId !== 'string' || !item.requestId || !item.envelope) throw new Error('REQUEST_RECORD_INVALID')
    const request = await decryptRequestAsAdmin(privateKey, workspaceId, item.envelope)
    if (item.requestId !== request.requestId || request.workspaceId !== current.workspaceId || request.assistantId !== current.assistantId) throw new Error('REQUEST_IDENTITY_MISMATCH')
    requests.push(request)
  }
  return requests
}
