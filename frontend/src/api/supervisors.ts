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

export type EvidenceWorkspaceReference = {
  id: string
  title: string | null
  authors_text: string | null
  publication_year: number | null
  doi: string | null
  raw_text: string
  verification_status: string | null
  verification_confidence: number | null
  matched_venue: string | null
  uncertainty_flags: string[]
  linked_claim_count: number
}

export type EvidenceWorkspaceClaim = {
  id: string
  claim_text: string
  paragraph_index: number
  claim_type: string
  extraction_confidence: number
  logical_consistency_status: string
  argument_strength: number
  support_status: string
  factuality_status: string
  alignment_score: number
  explanation: string
  citation_id: string | null
  citation_text: string | null
  reference_id: string | null
  uncertainty_flags: string[]
  requires_human_review: boolean
}

export type EvidenceWorkspace = {
  submission_id: string
  thesis_version_id: string
  parsed_document_id: string
  claim_analysis_run_id: string | null
  title: string
  student_id: string
  student_name: string
  supervisor_id: string
  generated_at: string
  claim_count: number
  reference_count: number
  review_required_count: number
  claims: EvidenceWorkspaceClaim[]
  references: EvidenceWorkspaceReference[]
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

export async function fetchEvidenceWorkspace(
  supervisorId: string,
  submissionId: string,
): Promise<EvidenceWorkspace> {
  const response = await fetch(
    `/api/supervisors/${supervisorId}/submissions/${submissionId}/evidence-workspace`,
  )
  return parseResponse<EvidenceWorkspace>(response)
}
