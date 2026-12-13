import { z } from 'zod'

const confirmation = z.object({
  workspaceId: z.string().min(1),
  id: z.string().min(1),
  assignmentId: z.string().min(1),
  expectedVersion: z.number().int().positive(),
  type: z.literal('CONFIRM_ASSIGNMENT'),
}).strict()

interface PilotMaster {
  workspaceId: string
  activeAssistantIds: readonly string[]
  assignments: readonly {
    id: string
    assistantId: string
    version: number
    status: string
  }[]
  acceptedRequests: readonly (z.infer<typeof confirmation> & { assistantId: string })[]
}

// The caller supplies the assistant identity from the verified request channel.
export function approveConfirmation(
  master: PilotMaster,
  assistantId: string,
  input: unknown,
): { status: 'approved' | 'duplicate' | 'stale' | 'rejected'; master: PilotMaster } {
  const parsed = confirmation.safeParse(input)
  if (!parsed.success || !master.activeAssistantIds.includes(assistantId)) {
    return { status: 'rejected', master }
  }
  const request = parsed.data
  const assignment = master.assignments.find(({ id }) => id === request.assignmentId)
  if (request.workspaceId !== master.workspaceId || assignment?.assistantId !== assistantId) {
    return { status: 'rejected', master }
  }
  const accepted = master.acceptedRequests.find((entry) => entry.id === request.id && entry.assistantId === assistantId)
  if (accepted) {
    const matches = accepted.assignmentId === request.assignmentId && accepted.expectedVersion === request.expectedVersion
    return { status: matches ? 'duplicate' : 'rejected', master }
  }
  if (assignment.version !== request.expectedVersion) return { status: 'stale', master }
  if (assignment.status !== 'PENDING' && assignment.status !== 'NEEDS_CLARIFICATION') {
    return { status: 'rejected', master }
  }
  return {
    status: 'approved',
    master: {
      ...master,
      assignments: master.assignments.map((entry) =>
        entry === assignment ? { ...entry, status: 'CONFIRMED', version: entry.version + 1 } : entry,
      ),
      acceptedRequests: [...master.acceptedRequests, { ...request, assistantId }],
    },
  }
}
