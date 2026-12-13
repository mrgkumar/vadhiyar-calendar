import { expect, it } from 'vitest'
import { approveConfirmation } from './pilotApproval'

const master = {
  workspaceId: 'fictional-workspace',
  activeAssistantIds: ['fictional-assistant'],
  assignments: [{ id: 'fictional-assignment', assistantId: 'fictional-assistant', version: 1, status: 'PENDING' as const }],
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
  const result = approveConfirmation(master, 'fictional-assistant', request)
  expect(result.status).toBe('approved')
  expect(result.master.assignments[0]).toMatchObject({ version: 2, status: 'CONFIRMED' })
  expect(approveConfirmation(result.master, 'fictional-assistant', request)).toEqual({
    status: 'duplicate', master: result.master,
  })
  expect(master.assignments[0].status).toBe('PENDING')
})

it('rejects stale versions without changing the master', () => {
  expect(approveConfirmation(master, 'fictional-assistant', { ...request, expectedVersion: 2 }))
    .toEqual({ status: 'stale', master })
})

it('rejects requests from another assistant, a revoked assistant, or another workspace', () => {
  expect(approveConfirmation(master, 'other-assistant', request).status).toBe('rejected')
  expect(approveConfirmation({ ...master, activeAssistantIds: [] }, 'fictional-assistant', request).status).toBe('rejected')
  expect(approveConfirmation(master, 'fictional-assistant', { ...request, workspaceId: 'other' }).status).toBe('rejected')
})
