import { expect, it } from 'vitest'
import { approveConfirmation } from './pilotApproval'

const master = {
  workspaceId: 'demo-workspace',
  activeAssistantIds: ['demo-assistant'],
  assignments: [{ id: 'demo-assignment', assistantId: 'demo-assistant', version: 1, status: 'PENDING' as const }],
  acceptedRequests: [],
}
const request = {
  workspaceId: master.workspaceId,
  id: 'request-1',
  assignmentId: master.assignments[0].id,
  expectedVersion: 1,
  type: 'CONFIRM_ASSIGNMENT',
}

it('applies a confirmation once and records the request with the change', () => {
  const result = approveConfirmation(master, 'demo-assistant', request)
  expect(result.status).toBe('approved')
  expect(result.master.assignments[0]).toMatchObject({ version: 2, status: 'CONFIRMED' })
  expect(approveConfirmation(result.master, 'demo-assistant', request)).toEqual({
    status: 'duplicate', master: result.master,
  })
  expect(master.assignments[0].status).toBe('PENDING')
})

it('rejects stale versions without changing the master', () => {
  expect(approveConfirmation(master, 'demo-assistant', { ...request, expectedVersion: 2 }))
    .toEqual({ status: 'stale', master })
})

it('rejects requests from another assistant, a revoked assistant, or another workspace', () => {
  expect(approveConfirmation(master, 'other-assistant', request).status).toBe('rejected')
  expect(approveConfirmation({ ...master, activeAssistantIds: [] }, 'demo-assistant', request).status).toBe('rejected')
  expect(approveConfirmation(master, 'demo-assistant', { ...request, workspaceId: 'other' }).status).toBe('rejected')
})
