import { readApiError } from './errors'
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
  /** How the signed-in supervisor relates to this item: 'main' if they decide
   *  it, 'co' if they only advise. null for an examiner, who is neither.
   *
   *  The screen uses it to withhold decision controls from an adviser - the API
   *  refuses them anyway, and offering a button that always fails is worse than
   *  not offering it. */
  viewer_role: 'main' | 'co' | null
}

/** A supervisor's judgement of one automated reference assertion.
 *
 * Optional per reference. An empty list means no reference was individually
 * judged - never that the supervisor agreed with the automated verdicts. */
export type ReferenceVerdict = {
  reference_id: string
  verdict: 'agree' | 'disagree' | 'unsure'
  note?: string
}

export type ReferenceVerdictDetail = ReferenceVerdict & {
  id: string
  expert_decision_id: string
  reference_verification_id: string | null
  assessed_source: string | null
  assessed_status: string | null
  note: string | null
  created_at: string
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
  reference_verdicts: ReferenceVerdictDetail[]
}

/** Which automated checks actually ran on this draft.
 *
 * An unrun check must never read as a check that found nothing wrong. */
export type CheckCoverage = {
  reference_count: number
  crossref_checked: number
  unconfirmed_count: number
  /** Unconfirmed references with no fabrication assessment, plus those whose
   *  assessment could not run. From the reviewer's seat these are the same
   *  thing: nobody checked whether the source exists. */
  fabrication_check_missing_count: number
  /** Three states, not a boolean: "the administrator turned this off" and "the
   *  administrator turned it on and this host cannot run it" are different
   *  problems with different owners.
   *
   *  ready       - enabled, and the CLI binary resolves on this host
   *  disabled    - switched off in admin settings; nothing is wrong
   *  unavailable - switched on, but the binary is missing: a deployment fault */
  ai_provider_state: 'ready' | 'disabled' | 'unavailable'
  vault_attached: boolean
}

/** A public-metadata candidate for a reference Crossref could not verify.
 * It is a prompt for supervisor review, never a confirmation or an automatic
 * addition to the project evidence library. */
export type ReferenceCrawlRecommendation = {
  reference_id: string
  bibliography_index: number | null
  submitted_title: string | null
  submitted_raw_text: string | null
  source_db: string | null
  candidate_title: string | null
  candidate_doi: string | null
  candidate_authors: string[]
  candidate_year: number | null
  candidate_url: string | null
  match_confidence: number | null
  candidate_count_checked: number
  best_candidate_title: string | null
  best_candidate_source: string | null
  best_match_confidence: number | null
  best_candidate_url: string | null
  best_candidate_year: number | null
  best_candidate_identity: { year_match: boolean | null; author_match: boolean | null } | null
  candidate_full_text_url: string | null
  /** author_uploaded | preprint | other - what the full-text link actually is. */
  candidate_copy_kind: string | null
  candidate_copy_label: string | null
  venue_check: VenueCheck | null
  candidate_license: string | null
  doi_resolution: DoiResolution | null
  candidate_oa_status: string | null
  second_brain_staging: SecondBrainStaging | null
  status: 'candidate_found' | 'no_candidate_found'
  created_at: string
}

/** A paper a supervisor approved for the Second Brain; the vault tooling imports it. */
export type SecondBrainStaging = {
  id: string
  doi: string
  title: string
  status: 'staged' | 'imported' | 'rejected'
  license: string | null
  created_at: string
  /** Hand-back from the vault's `import-staged` step; `failed` means it will retry. */
  import_result_json: {
    status: 'imported' | 'rejected' | 'failed'
    reason: string
    paper_note?: string | null
    duplicate?: boolean
    validation_passed?: boolean
  } | null
}

export async function stageForSecondBrain(
  submissionId: string,
  referenceId: string,
): Promise<SecondBrainStaging> {
  const response = await fetch(
    `/api/submissions/${submissionId}/references/${referenceId}/second-brain`,
    { method: 'POST' },
  )
  return parseResponse<SecondBrainStaging>(response)
}

/** What doi.org says about the DOI the student cited, across every registry. */
export type DoiResolution = {
  status: 'resolved' | 'not_registered' | 'lookup_failed'
  doi: string
  registered_title?: string
  registered_year?: number | null
  title_similarity?: number
  year_match?: boolean | null
  author_match?: boolean | null
  agrees?: boolean
}

export type VenueArticle = { title: string; page: string | null; doi: string | null }

/** Crossref table-of-contents check of the journal issue a reference cites. */
export type VenueCheck = {
  status:
    | 'found_in_issue'
    | 'pages_occupied'
    | 'not_in_issue'
    | 'issue_not_indexed'
    | 'journal_not_found'
    | 'lookup_failed'
  journal: string
  volume: string
  issue: string | null
  first_page: number
  last_page: number
  year: number | null
  issn?: string
  issue_article_count?: number
  issue_articles?: VenueArticle[]
  occupying_articles?: VenueArticle[]
  matched?: VenueArticle
}

export type ReviewQueueDetail = {
  item: ReviewQueueSummary
  parsed_document: ParsedDocumentDetail
  rubric_score: RubricScoreDetail
  risk_assessment: RiskAssessmentDetail
  decisions: ExpertDecisionDetail[]
  claim_analysis: ClaimAnalysisRun | null
  check_coverage: CheckCoverage | null
  crawl_recommendations: ReferenceCrawlRecommendation[]
  comments: ReviewComment[]
  council_deliberations: CouncilDeliberation[]
}

/** One escalation to THE_COUNCIL.
 *
 *  Members are kept alongside the Chairman's synthesis rather than replaced by
 *  it: the disagreement is what justified escalating, and it is what lets a
 *  supervisor judge whether the synthesis deserves their trust. */
export type CouncilDeliberation = {
  id: string
  reference_id: string | null
  subject: string
  question: string
  /** Why one model could not settle it. */
  escalation_reason: string
  provider: string
  model: string
  member_responses: { soul: string; response: string }[]
  chairman_verdict: string | null
  /** complete - members spoke and the chairman synthesised
   *  partial  - members spoke, nobody synthesised; disagreement unresolved
   *  failed   - nothing obtained, recorded so the attempt is not invisible */
  status: 'complete' | 'partial' | 'failed'
  created_at: string
}

/** An advisory note on a review item.
 *
 * Carries no academic authority: a co-supervisor advises, the main supervisor
 * decides. `author_role` is frozen at write time, so a note stays readable as
 * either the deciding supervisor's own reasoning or an adviser's input even
 * after assignments change. */
export type ReviewComment = {
  id: string
  review_queue_item_id: string
  submission_id: string
  author_user_id: string
  author_name: string
  author_role: 'main' | 'co'
  body: string
  created_at: string
}

export type ExpertDecisionPayload = {
  decision_type: 'approve' | 'reject' | 'revision_required'
  comments?: string
  supervisor_name?: string
  supervisor_email?: string
  reference_verdicts?: ReferenceVerdict[]
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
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

/** A supervisor's correction to a rubric pre-score.
 *
 * Recorded beside the engine's score, never over it, and deliberately does not
 * re-run routing - a correction must not become a side door to auto-approval. */
export type RubricOverridePayload = {
  existence_score: number
  credibility_score: number
  relevance_score: number
  accuracy_score: number
  reason: string
}

export type RubricOverrideDetail = RubricOverridePayload & {
  id: string
  rubric_score_id: string
  expert_decision_id: string | null
  supervisor_id: string | null
  total_score: number
  created_at: string
}

export async function submitRubricOverride(
  reviewQueueItemId: string,
  payload: RubricOverridePayload,
): Promise<RubricOverrideDetail> {
  const response = await fetch(`/api/review-queue/${reviewQueueItemId}/rubric-override`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })

  return parseResponse<RubricOverrideDetail>(response)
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

export async function fetchReviewComments(
  reviewQueueItemId: string,
): Promise<ReviewComment[]> {
  const response = await fetch(`/api/review-queue/${reviewQueueItemId}/comments`)
  const payload = await parseResponse<{ comments: ReviewComment[] }>(response)
  return payload.comments
}

export async function submitReviewComment(
  reviewQueueItemId: string,
  body: string,
): Promise<ReviewComment> {
  const response = await fetch(`/api/review-queue/${reviewQueueItemId}/comments`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ body }),
  })

  return parseResponse<ReviewComment>(response)
}
