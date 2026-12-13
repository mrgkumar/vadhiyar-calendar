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
  requests: Array<{ requestId: string; envelope: PilotEnvelope & { wrappedKey: number[] } }>
}

export async function appendPilotRequest(
  store: PilotFileStore,
  publicKeyJwk: JsonWebKey,
  _workspaceId: string,
  fileId: string,
  request: PilotMutationRequest,
): Promise<void> {
  const current = await store.read(fileId) as PilotRequestFile
  const requests = current.requests ?? []
  if (requests.some((item) => item.requestId === request.requestId)) return
  const envelope = await encryptRequestForAdmin(publicKeyJwk, request)
  await store.write(fileId, { version: 1, requests: [...requests, { requestId: request.requestId, envelope }] })
}

export async function readPilotRequests(
  store: PilotFileStore,
  privateKey: CryptoKey,
  workspaceId: string,
  fileId: string,
): Promise<PilotMutationRequest[]> {
  const current = await store.read(fileId) as PilotRequestFile
  const requests: PilotMutationRequest[] = []
  for (const item of current.requests ?? []) requests.push(await decryptRequestAsAdmin(privateKey, workspaceId, item.envelope))
  return requests
}
