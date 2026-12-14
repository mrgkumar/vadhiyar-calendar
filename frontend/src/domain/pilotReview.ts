import type { PilotFileStore } from './pilotWorkspace'
import { readPilotRequests, type PilotMutationRequest } from './pilotRequests'
import { approveConfirmation } from './pilotApproval'

export type PilotReviewDecision = 'APPROVE' | 'REJECT'
export type PilotReviewStatus = 'APPROVED' | 'DUPLICATE' | 'STALE' | 'REJECTED' | 'REVOKED'

export interface PilotReviewMaster {
  workspaceId: string
  activeAssistantIds: readonly string[]
  assignments: readonly { id: string; assistantId: string; version: number; status: string }[]
  acceptedRequests: readonly { id: string; assistantId: string; assignmentId: string; expectedVersion: number; workspaceId: string; type: 'CONFIRM_ASSIGNMENT' }[]
}

export async function readPendingPilotRequests(store: PilotFileStore, privateKey: CryptoKey, workspaceId: string, fileId: string, binding?: { assistantId: string; recipient: string; requestKeyFingerprint: string }): Promise<PilotMutationRequest[]> {
  return readPilotRequests(store, privateKey, workspaceId, fileId, binding)
}

export function reviewPilotRequest(
  master: PilotReviewMaster,
  request: PilotMutationRequest,
  decision: PilotReviewDecision,
  reason = 'Admin rejected this request.',
): { status: PilotReviewStatus; master: PilotReviewMaster; reason?: string } {
  if (decision === 'REJECT') return { status: 'REJECTED', master, reason }
  if (request.type !== 'CONFIRM_ASSIGNMENT') return { status: 'REJECTED', master, reason: 'Unsupported mutation type.' }
  if (!master.activeAssistantIds.includes(request.assistantId)) return { status: 'REVOKED', master, reason: 'Assistant membership is no longer active.' }
  const result = approveConfirmation(master, request.assistantId, {
    id: request.requestId, workspaceId: request.workspaceId, assignmentId: request.assignmentId,
    expectedVersion: request.expectedVersion, type: request.type,
  })
  const status: PilotReviewStatus = result.status === 'approved' ? 'APPROVED' : result.status === 'duplicate' ? 'DUPLICATE' : result.status === 'stale' ? 'STALE' : 'REJECTED'
  return { status, master: result.master as PilotReviewMaster, reason: status === 'STALE' ? 'Assignment version is stale.' : undefined }
}
/* global CryptoKey */

