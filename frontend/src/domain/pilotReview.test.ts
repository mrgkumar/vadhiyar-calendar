import { expect, it } from 'vitest'
import { reviewPilotRequest } from './pilotReview'

const master = {
  workspaceId: 'workspace', activeAssistantIds: ['assistant-1'],
  assignments: [{ id: 'assignment-1', assistantId: 'assistant-1', version: 1, status: 'PENDING' as const }], acceptedRequests: [],
}
const request = { requestId: 'request-1', workspaceId: 'workspace', assistantId: 'assistant-1', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT' as const, createdAt: '2026-01-01T00:00:00Z' }

it('approves a request exactly once and increments the assignment version once', () => {
  const approved = reviewPilotRequest(master, request, 'APPROVE')
  expect(approved.status).toBe('APPROVED')
  expect(approved.master.assignments[0]).toMatchObject({ status: 'CONFIRMED', version: 2 })
  expect(reviewPilotRequest(approved.master, request, 'APPROVE').status).toBe('DUPLICATE')
})

it('keeps stale and rejected requests reviewable without changing the master', () => {
  expect(reviewPilotRequest(master, { ...request, expectedVersion: 2 }, 'APPROVE')).toMatchObject({ status: 'STALE', master })
  expect(reviewPilotRequest(master, request, 'REJECT', 'Fictional review reason')).toMatchObject({ status: 'REJECTED', reason: 'Fictional review reason', master })
  expect(reviewPilotRequest({ ...master, activeAssistantIds: [] }, request, 'APPROVE').status).toBe('REVOKED')
})

it('rejects unsupported mutation types', () => {
  expect(reviewPilotRequest(master, { ...request, type: 'CHANGE_TIME' as never }, 'APPROVE').status).toBe('REJECTED')
})
