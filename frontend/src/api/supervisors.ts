import type { SubmissionDetail } from './submissions'

export type CountMetric = {
  label: string
  count: number
}

export type ConfidenceOutcomeMetric = {
  decision_type: string
  count: number
  average_confidence: number
}

export type CommonIssueMetric = {
  issue: string
  count: number
}

export type ExpertFeedbackDatum = {
  submission_id: string
  risk_level: string
  confidence: number
  routing_decision: string
  decision_type: string
  overrides_routing: boolean
  decided_at: string
}

export type SupervisorDashboard = {
  supervisor_id: string
  assigned_submission_count: number
  pending_review_count: number
  in_review_count: number
  completed_decision_count: number
  auto_approved_count: number
  risk_trends: CountMetric[]
  decision_outcomes: CountMetric[]
  confidence_by_decision: ConfidenceOutcomeMetric[]
  common_issues: CommonIssueMetric[]
  expert_feedback_dataset: ExpertFeedbackDatum[]
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Request failed with status ${response.status}`)
  }

  return response.json() as Promise<T>
}

export async function fetchSupervisorDashboard(
  supervisorId: string,
): Promise<SupervisorDashboard> {
  const response = await fetch(`/api/supervisors/${supervisorId}/dashboard`)
  return parseResponse<SupervisorDashboard>(response)
}

export async function fetchSupervisorSubmissions(
  supervisorId: string,
): Promise<SubmissionDetail[]> {
  const response = await fetch(`/api/supervisors/${supervisorId}/submissions`)
  const payload = await parseResponse<{ items: SubmissionDetail[] }>(response)
  return payload.items
}
