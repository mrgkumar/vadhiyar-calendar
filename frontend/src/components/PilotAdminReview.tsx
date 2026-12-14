import { useState } from 'react'
import type { PilotMutationRequest } from '../domain/pilotRequests'
import { reviewPilotRequest, type PilotReviewDecision, type PilotReviewMaster } from '../domain/pilotReview'

export function PilotAdminReview({ master, requests, onMasterChange, onDecision }: { master: PilotReviewMaster; requests: PilotMutationRequest[]; onMasterChange: (master: PilotReviewMaster) => void; onDecision?: (request: PilotMutationRequest, decision: PilotReviewDecision) => Promise<void> }) {
  const [message, setMessage] = useState<string>()
  const decide = async (request: PilotMutationRequest, decision: PilotReviewDecision) => {
    if (onDecision) { await onDecision(request, decision); return }
    const result = reviewPilotRequest(master, request, decision)
    if (result.status === 'APPROVED') onMasterChange(result.master)
    setMessage(`${request.requestId}: ${result.status}${result.reason ? ` · ${result.reason}` : ''}`)
  }
  return <section className="panel"><h2>Assistant review queue</h2>{requests.length ? requests.map((request) => <article className="attention" key={request.requestId}><strong>{request.type} · {request.assignmentId}</strong><span>{request.assistantId} · expected version {request.expectedVersion}</span><div className="row-actions"><button type="button" onClick={() => void decide(request, 'APPROVE')}>Approve</button><button type="button" className="secondary" onClick={() => void decide(request, 'REJECT')}>Reject</button></div></article>) : <p className="muted">No assistant requests are waiting for review.</p>}{message && <p className="muted">{message}</p>}</section>
}
