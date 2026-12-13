/* global CryptoKey */

import type { PilotFileStore } from './pilotWorkspace'
import { decryptPilotData, encryptPilotData, type PilotEnvelope } from './pilotEncryption'

export interface PilotMutationRequest {
  requestId: string
  workspaceId: string
  assistantId: string
  assignmentId: string
  expectedVersion: number
  type: 'CONFIRM_ASSIGNMENT'
  createdAt: string
}

export async function appendPilotRequest(
  store: PilotFileStore,
  key: CryptoKey,
  workspaceId: string,
  fileId: string,
  request: PilotMutationRequest,
): Promise<void> {
  const envelope = await store.read(fileId) as PilotEnvelope
  const current = await decryptPilotData(key, workspaceId, 'assistant-requests', envelope) as { requests?: PilotMutationRequest[] }
  const requests = current.requests ?? []
  if (requests.some((item) => item.requestId === request.requestId)) return
  await store.write(fileId, await encryptPilotData(key, workspaceId, 'assistant-requests', { requests: [...requests, request] }))
}

export async function readPilotRequests(
  store: PilotFileStore,
  key: CryptoKey,
  workspaceId: string,
  fileId: string,
): Promise<PilotMutationRequest[]> {
  const envelope = await store.read(fileId) as PilotEnvelope
  const current = await decryptPilotData(key, workspaceId, 'assistant-requests', envelope) as { requests?: PilotMutationRequest[] }
  return current.requests ?? []
}
