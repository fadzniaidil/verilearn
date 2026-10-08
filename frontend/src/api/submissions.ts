import { readApiError } from './errors'
export type ThesisVersion = {
  id: string
  version_number: number
  original_filename: string
  file_mime_type: string | null
  file_size_bytes: number | null
  upload_status: string
  markdown_path: string | null
  markdown_status: string
  markdown_engine: string | null
  markdown_warnings: string[]
  markdown_error: string | null
  /** The Claude hallucination check on this draft.
   *
   *  Five states, because "nobody has checked this" and "the check found
   *  nothing" must never read the same on screen:
   *    not_started - uploaded before automatic checking existed
   *    queued      - upload accepted, the check has not begun
   *    running     - the model is being called
   *    complete    - finished (read `verification_error` for stages inside the
   *                  run that could not execute)
   *    failed      - could not complete; the draft is unverified and was routed
   *                  to supervisor review */
  verification_state: 'not_started' | 'queued' | 'running' | 'complete' | 'failed'
  verification_started_at: string | null
  verification_finished_at: string | null
  /** Plain language, written for the student to read. */
  verification_error: string | null
  uploaded_at: string
}

export type SubmissionDetail = {
  id: string
  student_id: string
  title: string
  programme: string | null
  status: string
  current_version_id: string | null
  student_name: string
  student_email: string
  supervisor_id: string | null
  supervisor_name: string | null
  supervisor_email: string | null
  created_at: string
  updated_at: string
  versions: ThesisVersion[]
}

export type CitationDetail = {
  id: string
  raw_text: string
  normalized_text: string
  context_text: string
  paragraph_index: number
  character_start: number | null
  character_end: number | null
  extraction_confidence: number
  uncertainty_flags: string[]
}

export type ReferenceDetail = {
  id: string
  raw_text: string
  title: string | null
  authors_text: string | null
  publication_year: number | null
  doi: string | null
  bibliography_index: number
  extraction_confidence: number
  uncertainty_flags: string[]
  /** Always the Crossref record. */
  latest_verification: ReferenceVerificationDetail | null
  /** The AI's separate opinion on whether the work looks real. Kept apart from
      the Crossref record so neither hides the other's evidence. */
  plausibility_assessment: ReferenceVerificationDetail | null
}

export type ReferenceVerificationDetail = {
  id: string
  reference_id: string
  source: string
  status: string
  matched_doi: string | null
  matched_title: string | null
  matched_authors_text: string | null
  matched_publication_year: number | null
  matched_venue: string | null
  confidence: number
  match_explanation: string
  uncertainty_flags: string[]
  evidence_json: ReferenceVerificationEvidence
  created_at: string
}

export type ReferenceVerificationEvidence = {
  module?: string
  source?: string
  lookup_key?: string
  lookup_type?: string
  request_url?: string | null
  status_code?: number | null
  match_features?: {
    doi_match?: boolean
    title_similarity?: number
    author_overlap?: number
    publication_year_match?: boolean
    publication_year_conflict?: boolean
    lookup_type?: string | null
  }
  matched_metadata?: Record<string, string | number | null>
  error_message?: string | null
}

export type ReferenceVerificationBatch = {
  submission_id: string
  parsed_document_id: string
  verifications: ReferenceVerificationDetail[]
}

export type RubricScoreDetail = {
  id: string
  parsed_document_id: string
  thesis_version_id: string
  existence_score: number
  credibility_score: number
  relevance_score: number
  accuracy_score: number
  total_score: number
  explanation: Record<string, string>
  created_at: string
  /* Supervisor corrections, newest first. The scores above always remain the
     engine's own output - an override sits beside it, never over it. */
  overrides: RubricScoreOverrideDetail[]
}

export type RubricScoreOverrideDetail = {
  id: string
  rubric_score_id: string
  expert_decision_id: string | null
  supervisor_id: string | null
  existence_score: number
  credibility_score: number
  relevance_score: number
  accuracy_score: number
  total_score: number
  reason: string
  created_at: string
}

export type RiskAssessmentDetail = {
  id: string
  rubric_score_id: string
  parsed_document_id: string
  thesis_version_id: string
  risk_level: string
  confidence: number
  routing_decision: string
  priority: string
  explanation: string
  uncertainty_flags: string[]
  /* The confidence threshold in force when this was routed. null on rows written
     before provenance was recorded - not backfilled, because inventing a
     threshold for a past decision is worse than admitting it is unknown. */
  high_confidence_threshold: number | null
  created_at: string
}

export type ReviewQueueItemDetail = {
  id: string
  submission_id: string
  parsed_document_id: string
  risk_assessment_id: string
  status: string
  priority: string
  reason: string
  created_at: string
  updated_at: string
}

export type ScoringResult = {
  submission_id: string
  rubric_score: RubricScoreDetail
  risk_assessment: RiskAssessmentDetail
  review_queue_item: ReviewQueueItemDetail | null
}

export type ParsedDocumentDetail = {
  id: string
  thesis_version_id: string
  parser_name: string
  parser_version: string
  source_format: string
  status: string
  paragraph_count: number
  citation_count: number
  reference_count: number
  uncertainty_flags: string[]
  created_at: string
  citations: CitationDetail[]
  references: ReferenceDetail[]
}

export type SubmissionAnalysis = {
  submission_id: string
  current_version_id: string | null
  analyses: ParsedDocumentDetail[]
}

export type ClaimEvidenceDetail = {
  id: string
  claim_id: string
  citation_id: string | null
  reference_id: string | null
  alignment_score: number
  support_status: string
  factuality_status: string
  verification_status: string | null
  verification_confidence: number | null
  explanation: string
  evidence_json: {
    citation_text?: string | null
    reference_text?: string | null
    ingested_paper_excerpts?: Array<{
      evidence_id: string
      paper_id: string
      paper_title: string
      doi: string | null
      review_status: string
      exact_reference_match: boolean
      retrieval_score: number
      excerpt: string
    }>
    ai_assessment?: {
      provider: string
      model: string
      prompt_version: string
      support_status: string
      confidence: number
      failure_mode: string
      explanation: string
      requires_human_review: boolean
      evidence_ids: string[]
    }
  }
  uncertainty_flags: string[]
  created_at: string
}

export type ClaimDetail = {
  id: string
  claim_text: string
  paragraph_index: number
  sentence_index: number
  claim_type: string
  extraction_confidence: number
  logical_consistency_status: string
  argument_strength: number
  uncertainty_flags: string[]
  created_at: string
  evidence: ClaimEvidenceDetail[]
}

export type ClaimAnalysisRun = {
  id: string
  parsed_document_id: string
  thesis_version_id: string
  analyzer_name: string
  analyzer_version: string
  status: string
  claim_count: number
  supported_count: number
  review_required_count: number
  uncertainty_flags: string[]
  created_at: string
  claims: ClaimDetail[]
}

export type HallucinationSummary = {
  references_total: number
  references_confirmed: number
  references_assessed_for_fabrication: number
  references_likely_fabricated: number
  references_indeterminate: number
  claims_total: number
  claims_requiring_review: number
  claims_flagged_possible_hallucination: number
}

/** Result of `POST /api/submissions/{id}/verify` — stage 02 run end to end. */
export type VerificationRunResult = {
  submission_id: string
  parsed_document: ParsedDocumentDetail | null
  plausibility_assessments: ReferenceVerificationDetail[]
  claim_analysis: ClaimAnalysisRun | null
  scoring: ScoringResult | null
  summary: HallucinationSummary
  stages_failed: string[]
  notes: string[]
  requires_human_review: boolean
}

export type CreateSubmissionPayload = {
  title: string
  student_name: string
  student_email: string
  programme?: string
  supervisor_name?: string
  supervisor_email?: string
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const fallback = `Request failed with status ${response.status}`
    const responseText = await response.text()
    let message = responseText
    try {
      const body = JSON.parse(responseText) as { detail?: string | Array<{ msg?: string }> }
      const detail = Array.isArray(body.detail)
        ? body.detail.map((item) => item.msg).filter(Boolean).join('. ')
        : body.detail
      if (detail) message = detail
    } catch {
      // Non-JSON errors remain useful as plain response text.
    }
    throw new Error(message || fallback)
  }

  return response.json() as Promise<T>
}

export async function createSubmission(
  payload: CreateSubmissionPayload,
): Promise<SubmissionDetail> {
  const response = await fetch('/api/submissions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  return parseResponse<SubmissionDetail>(response)
}

export async function uploadThesisVersion(
  submissionId: string,
  file: File,
): Promise<SubmissionDetail> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`/api/submissions/${submissionId}/versions`, {
    method: 'POST',
    body: formData,
  })

  return parseResponse<SubmissionDetail>(response)
}

export async function analyzeSubmissionClaims(submissionId: string): Promise<ClaimAnalysisRun> {
  const response = await fetch(`/api/submissions/${submissionId}/analyze-claims`, { method: 'POST' })
  return parseResponse<ClaimAnalysisRun>(response)
}

export async function fetchSubmissionClaims(submissionId: string): Promise<ClaimAnalysisRun | null> {
  const response = await fetch(`/api/submissions/${submissionId}/claims`)
  const payload = await parseResponse<{ analyses: ClaimAnalysisRun[] }>(response)
  return payload.analyses[0] ?? null
}

export async function fetchThesisVersionMarkdown(
  submissionId: string,
  versionId: string,
): Promise<string> {
  const response = await fetch(
    `/api/submissions/${submissionId}/versions/${versionId}/markdown`,
  )

  if (!response.ok) {
    throw new Error(await readApiError(response, `Markdown failed with status ${response.status}`))
  }

  return response.text()
}

export async function convertThesisVersionMarkdown(
  submissionId: string,
  versionId: string,
): Promise<SubmissionDetail> {
  const response = await fetch(
    `/api/submissions/${submissionId}/versions/${versionId}/markdown`,
    {
      method: 'POST',
    },
  )

  return parseResponse<SubmissionDetail>(response)
}

export async function runAIVerification(
  submissionId: string,
): Promise<VerificationRunResult> {
  const response = await fetch(`/api/submissions/${submissionId}/verify`, {
    method: 'POST',
  })

  return parseResponse<VerificationRunResult>(response)
}

export async function analyzeSubmission(
  submissionId: string,
): Promise<ParsedDocumentDetail> {
  const response = await fetch(`/api/submissions/${submissionId}/analyze`, {
    method: 'POST',
  })

  return parseResponse<ParsedDocumentDetail>(response)
}

export async function fetchSubmissionAnalysis(
  submissionId: string,
): Promise<SubmissionAnalysis> {
  const response = await fetch(`/api/submissions/${submissionId}/analysis`)

  return parseResponse<SubmissionAnalysis>(response)
}

export async function verifySubmissionReferences(
  submissionId: string,
): Promise<ReferenceVerificationBatch> {
  const response = await fetch(
    `/api/submissions/${submissionId}/verify-references`,
    {
      method: 'POST',
    },
  )

  return parseResponse<ReferenceVerificationBatch>(response)
}

export async function scoreSubmission(
  submissionId: string,
): Promise<ScoringResult> {
  const response = await fetch(`/api/submissions/${submissionId}/score`, {
    method: 'POST',
  })

  return parseResponse<ScoringResult>(response)
}
