// @vitest-environment node
import { expect, it } from 'vitest'
import { createPilotKey } from './pilotEncryption'
import { reviewAndPublishPilotRequest } from './pilotLoop'
import type { PilotFileStore } from './pilotWorkspace'

class MemoryFiles implements PilotFileStore {
  value: unknown
  writes = 0
  async create(_name: string, value: unknown): Promise<{ id: string }> { this.value = value; return { id: 'projection' } }
  async read(): Promise<unknown> { return this.value }
  async write(_id: string, value: unknown): Promise<void> { this.writes += 1; this.value = value }
}

it('approves one local request and publishes the updated assistant projection', async () => {
  const master = {
    workspaceId: 'workspace', activeAssistantIds: ['assistant-1'],
    assignments: [{ id: 'assignment-1', assistantId: 'assistant-1', version: 1, status: 'PENDING' }], acceptedRequests: [],
  }
  const result = await reviewAndPublishPilotRequest({
    master,
    projectionMaster: { datasetGeneration: 'generation-1', events: [{ id: 'event-1', title: 'Demo ceremony' }], assignments: [{ id: 'assignment-1', eventId: 'event-1', assistantId: 'assistant-1', assignmentStatus: 'PENDING', version: 1 }], tasks: [] },
    request: { requestId: 'request-1', workspaceId: 'workspace', assistantId: 'assistant-1', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT', createdAt: '2026-12-14T00:00:00Z' },
    membership: { assistantId: 'assistant-1', email: 'assistant@example.test', authorizationVersion: 1, expiresAt: '2027-01-01T00:00:00Z' },
    projectionKey: await createPilotKey(), projectionStore: new MemoryFiles(), projectionFileId: 'projection',
  })
  expect(result).toMatchObject({ status: 'APPROVED', projectionPublished: true })
  expect(result.master.assignments[0]).toMatchObject({ status: 'CONFIRMED', version: 2 })
})

it('does not publish a second decision when the same request is replayed', async () => {
  const master = {
    workspaceId: 'workspace', activeAssistantIds: ['assistant-1'],
    assignments: [{ id: 'assignment-1', assistantId: 'assistant-1', version: 1, status: 'PENDING' }], acceptedRequests: [],
  }
  const request = { requestId: 'request-replay', workspaceId: 'workspace', assistantId: 'assistant-1', assignmentId: 'assignment-1', expectedVersion: 1, type: 'CONFIRM_ASSIGNMENT' as const, createdAt: '2026-12-14T00:00:00Z' }
  const projectionStore = new MemoryFiles()
  const projectionKey = await createPilotKey()
  const input = {
    master,
    projectionMaster: { datasetGeneration: 'generation-1', events: [{ id: 'event-1', title: 'Demo ceremony' }], assignments: [{ id: 'assignment-1', eventId: 'event-1', assistantId: 'assistant-1', assignmentStatus: 'PENDING', version: 1 }], tasks: [] },
    request,
    membership: { assistantId: 'assistant-1', email: 'assistant@example.test', authorizationVersion: 1, expiresAt: '2027-01-01T00:00:00Z' },
    projectionKey, projectionStore, projectionFileId: 'projection',
  }
  const first = await reviewAndPublishPilotRequest(input)
  const second = await reviewAndPublishPilotRequest({ ...input, master: first.master })
  expect(first).toMatchObject({ status: 'APPROVED', projectionPublished: true })
  expect(second).toMatchObject({ status: 'DUPLICATE', projectionPublished: false })
  expect(second.master).toEqual(first.master)
  expect(projectionStore.writes).toBe(1)
})
