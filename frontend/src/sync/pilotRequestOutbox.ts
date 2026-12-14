import type { VadhiyarDatabase, PendingMutation } from '../db/database'
import { enqueueMutation } from './outbox'
import { appendPilotRequest, PilotWriteOutcomeUnknownError, type PilotMutationRequest } from '../domain/pilotRequests'
import type { PilotFileStore } from '../domain/pilotWorkspace'

export async function enqueuePilotRequest(db: VadhiyarDatabase, request: PilotMutationRequest): Promise<PendingMutation> {
  return enqueueMutation(db, {
    requestId: request.requestId,
    entityType: 'assignments',
    entityId: request.assignmentId,
    operation: 'UPDATE',
    baseVersion: request.expectedVersion,
    payload: { pilotRequest: request },
  })
}

export async function flushPilotRequest(
  store: PilotFileStore,
  adminPublicKeyJwk: JsonWebKey,
  request: PilotMutationRequest,
  requestFileId: string,
): Promise<'SUBMITTED' | 'RETRY' | 'WRITE_OUTCOME_UNKNOWN' | 'NEEDS_REVIEW'> {
  try {
    await appendPilotRequest(store, adminPublicKeyJwk, request.workspaceId, requestFileId, request)
    return 'SUBMITTED'
  } catch (error) {
    if (error instanceof PilotWriteOutcomeUnknownError) return 'WRITE_OUTCOME_UNKNOWN'
    return error instanceof TypeError ? 'RETRY' : 'NEEDS_REVIEW'
  }
}
/* global JsonWebKey */

