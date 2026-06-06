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
  latest_verification: ReferenceVerificationDetail | null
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
  evidence_json: ReferenceCrawlerEvidence
  created_at: string
}

export type ReferenceCrawlerEvidence = {
  module?: string
  target_sources?: string[]
  searched_sources?: string[]
  disabled_sources?: Array<{
    source: string
    reason: string
  }>
  indexed_sources?: string[]
  match_features?: {
    doi_match?: boolean
    title_similarity?: number
    author_overlap?: number
    publication_year_match?: boolean
    publication_year_conflict?: boolean
    lookup_type?: string | null
  }
  source_results?: Array<{
    source: string
    enabled: boolean
    lookup_key: string | null
    request_url: string | null
    status_code: number | null
    existence_status: string
    indexed: boolean
    error_message: string | null
    matched_metadata: Record<string, string | number | null>
    notes: string[]
  }>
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
    const message = await response.text()
    throw new Error(message || `Request failed with status ${response.status}`)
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

export async function fetchThesisVersionMarkdown(
  submissionId: string,
  versionId: string,
): Promise<string> {
  const response = await fetch(
    `/api/submissions/${submissionId}/versions/${versionId}/markdown`,
  )

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Markdown failed with status ${response.status}`)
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
