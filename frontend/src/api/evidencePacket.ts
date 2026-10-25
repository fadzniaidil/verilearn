import { readApiError } from './errors'
import type { ParsedDocumentDetail, RiskAssessmentDetail, RubricScoreDetail } from './submissions'
import type { ExpertDecisionDetail } from './review'

export type AuditEntry = {
  action: string
  entity_type: string
  entity_id: string
  actor_user_id: string | null
  actor_name: string | null
  created_at: string
}

/** Everything on record for one thesis version.
 *
 * An export of stored rows only. Nothing is recomputed, so the packet always
 * shows the evidence the decision was actually made on — and anything never
 * recorded comes back null rather than being filled in. */
/** A decision with the version it actually judged.
 *
 * Decisions are submission-wide while a packet's analysis is scoped to one
 * version, so a decision made on v2 would otherwise read as though it judged the
 * current draft. */
export type PacketDecision = {
  decision: ExpertDecisionDetail
  thesis_version_number: number | null
}

export type EvidencePacket = {
  submission_id: string
  title: string
  programme: string | null
  student_name: string
  supervisor_name: string | null
  thesis_version_id: string
  version_number: number
  uploaded_at: string
  generated_at: string
  parsed_document: ParsedDocumentDetail | null
  rubric_score: RubricScoreDetail | null
  risk_assessment: RiskAssessmentDetail | null
  decisions: PacketDecision[]
  audit_trail: AuditEntry[]
}

export async function fetchEvidencePacket(submissionId: string): Promise<EvidencePacket> {
  const response = await fetch(`/api/submissions/${submissionId}/evidence-packet`)
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
  }
  return response.json() as Promise<EvidencePacket>
}
