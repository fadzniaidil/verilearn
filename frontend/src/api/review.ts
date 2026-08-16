import type {
  ParsedDocumentDetail,
  ClaimAnalysisRun,
  RiskAssessmentDetail,
  RubricScoreDetail,
} from './submissions'

export type ReviewQueueSummary = {
  id: string
  submission_id: string
  title: string
  student_name: string
  supervisor_name: string | null
  status: string
  priority: string
  risk_level: string
  confidence: number
  total_score: number
  reason: string
  created_at: string
  updated_at: string
}

export type ExpertDecisionDetail = {
  id: string
  review_queue_item_id: string
  submission_id: string
  risk_assessment_id: string
  supervisor_id: string | null
  decision_type: string
  comments: string
  overrides_routing: boolean
  created_at: string
}

export type ReviewQueueDetail = {
  item: ReviewQueueSummary
  parsed_document: ParsedDocumentDetail
  rubric_score: RubricScoreDetail
  risk_assessment: RiskAssessmentDetail
  decisions: ExpertDecisionDetail[]
  claim_analysis: ClaimAnalysisRun | null
}

export type ExpertDecisionPayload = {
  decision_type: 'approve' | 'reject' | 'revision_required'
  comments?: string
  supervisor_name?: string
  supervisor_email?: string
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Request failed with status ${response.status}`)
  }

  return response.json() as Promise<T>
}

export async function fetchReviewQueue(): Promise<ReviewQueueSummary[]> {
  const response = await fetch('/api/review-queue')
  const payload = await parseResponse<{ items: ReviewQueueSummary[] }>(response)
  return payload.items
}

export async function fetchReviewQueueDetail(
  reviewQueueItemId: string,
): Promise<ReviewQueueDetail> {
  const response = await fetch(`/api/review-queue/${reviewQueueItemId}`)
  return parseResponse<ReviewQueueDetail>(response)
}

export async function submitExpertDecision(
  reviewQueueItemId: string,
  payload: ExpertDecisionPayload,
): Promise<ExpertDecisionDetail> {
  const response = await fetch(`/api/review-queue/${reviewQueueItemId}/decision`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  return parseResponse<ExpertDecisionDetail>(response)
}
