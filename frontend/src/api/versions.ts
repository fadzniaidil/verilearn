import { readApiError } from './errors'
/** What a revision actually changed, derived on read from the version ledger.
 *
 * Nothing here is stored: a persisted `inattention_score` would be a second copy
 * of a truth that already lives in the versions, analyses and feedback records,
 * free to drift from them. */

export type VersionSummary = {
  thesis_version_id: string
  version_number: number
  uploaded_at: string
}

export type ReferenceChangeKind =
  | 'resolved'
  | 'persisting'
  | 'newly_flagged'
  | 'unchanged_clear'
  | 'removed'
  | 'added_flagged'
  | 'added_clear'

export type ReferenceChange = {
  change: ReferenceChangeKind
  /** How confidently the two entries were identified as the same source. null
   *  means the reference was not matched across versions at all. */
  match_basis: 'doi' | 'title_and_year' | 'title' | null
  reference_id: string | null
  previous_reference_id: string | null
  title: string | null
  raw_text: string
  previous_status: string | null
  current_status: string | null
}

export type VersionComparison = {
  submission_id: string
  current: VersionSummary | null
  previous: VersionSummary | null
  feedback_delivered_between: boolean
  changes: ReferenceChange[]
  resolved_count: number
  persisting_count: number
  new_count: number
  unmatched_count: number
  /** Issues flagged, covered by feedback the student received, and still
   *  flagged. A count for a person to interpret, never a verdict. */
  persisting_after_feedback_count: number
}

export async function fetchVersionComparison(
  submissionId: string,
): Promise<VersionComparison> {
  const response = await fetch(`/api/submissions/${submissionId}/version-comparison`)
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
  }
  return response.json() as Promise<VersionComparison>
}
