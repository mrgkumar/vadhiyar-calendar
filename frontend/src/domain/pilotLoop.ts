/* global CryptoKey */

import type { PilotFileStore } from './pilotWorkspace'
import { publishAssistantProjection, type PilotMembership, type PilotProjectionMaster } from '../sync/pilotProjection'
import { reviewPilotRequest, type PilotReviewMaster, type PilotReviewStatus } from './pilotReview'
import type { PilotMutationRequest } from './pilotRequests'

export interface PilotApprovalLoopInput {
  master: PilotReviewMaster
  projectionMaster: PilotProjectionMaster
  request: PilotMutationRequest
  membership: PilotMembership
  projectionKey: CryptoKey
  projectionStore: PilotFileStore
  projectionFileId: string
}

export interface PilotApprovalLoopResult {
  status: PilotReviewStatus
  master: PilotReviewMaster
  projectionPublished: boolean
}

export async function reviewAndPublishPilotRequest(input: PilotApprovalLoopInput): Promise<PilotApprovalLoopResult> {
  const reviewed = reviewPilotRequest(input.master, input.request, 'APPROVE')
  if (reviewed.status !== 'APPROVED') return { status: reviewed.status, master: reviewed.master, projectionPublished: false }
  const updatedAssignments = input.projectionMaster.assignments.map((assignment) => {
    if (assignment.id !== input.request.assignmentId) return assignment
    return { ...assignment, assignmentStatus: 'CONFIRMED', version: (typeof assignment.version === 'number' ? assignment.version : 0) + 1 }
  })
  await publishAssistantProjection(input.projectionStore, input.projectionKey, input.master.workspaceId, input.projectionFileId, { ...input.projectionMaster, assignments: updatedAssignments }, input.membership)
  return { status: reviewed.status, master: reviewed.master, projectionPublished: true }
}
