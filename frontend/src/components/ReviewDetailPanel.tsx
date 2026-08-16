import type { ExpertDecisionPayload, ReviewQueueDetail } from '../api/review'
import type { DecisionFormState } from '../types'
import { Metric } from './Metric'
import { VerificationEvidenceSummary } from './VerificationEvidenceSummary'

/**
 * Shows flagged evidence beside verification and rubric signals, plus the
 * expert decision form when the signed-in role is allowed to decide.
 * Reused by the supervisor page (decisions enabled) and the examiner page
 * (read-only inspection).
 */
export function ReviewDetailPanel(props: {
  canDecide: boolean
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: (form: DecisionFormState) => void
  isSubmittingDecision: boolean
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
}) {
  const detail = props.reviewDetail
  if (!detail) {
    return (
      <div className="card">
        <div className="card-body p-4 empty-state">
          <h2 className="h5">Review Evidence</h2>
          <p className="text-sm text-secondary mb-0">
            Select a routed case to inspect citations, reference verification,
            scoring, and decision history.
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="card-header card-heading">
        <h2 className="h5">{detail.item.title}</h2>
        <p className="text-sm text-secondary mb-0">
          {detail.item.student_name} · {detail.item.status}
        </p>
      </div>
      <div className="card-body">
        <div className="row g-3 mb-4">
          <div className="col-md-3">
            <Metric label="Score" value={`${detail.rubric_score.total_score}/20`} />
          </div>
          <div className="col-md-3">
            <Metric label="Risk" value={detail.risk_assessment.risk_level} />
          </div>
          <div className="col-md-3">
            <Metric
              label="Confidence"
              value={`${Math.round(detail.risk_assessment.confidence * 100)}%`}
            />
          </div>
          <div className="col-md-3">
            <Metric label="Priority" value={detail.item.priority} />
          </div>
        </div>
        <p className="text-sm">{detail.risk_assessment.explanation}</p>
        <hr />
        <h3 className="h6">References</h3>
        <div className="evidence-list">
          {detail.parsed_document.references.slice(0, 6).map((reference) => (
            <div className="border-bottom py-3" key={reference.id}>
              <p className="text-sm font-weight-bold mb-1">
                {reference.title ?? 'Untitled reference'}
              </p>
              <p className="text-xs text-secondary mb-1">{reference.raw_text}</p>
              {reference.latest_verification && (
                <VerificationEvidenceSummary verification={reference.latest_verification} />
              )}
            </div>
          ))}
        </div>
        {detail.claim_analysis && (
          <section className="mt-4" aria-labelledby="review-claims-heading">
            <h3 className="h6" id="review-claims-heading">Claim-evidence analysis</h3>
            <p className="text-sm text-secondary">
              {detail.claim_analysis.claim_count} claims · {detail.claim_analysis.review_required_count} require expert review
            </p>
            <div className="d-grid gap-2">
              {detail.claim_analysis.claims.map((claim) => (
                <div className="metric-box" key={claim.id}>
                  <div className="d-flex flex-wrap gap-2 mb-2">
                    <span className="badge bg-gradient-secondary">{claim.claim_type}</span>
                    <span className={`badge ${claim.evidence[0]?.support_status === 'supported' ? 'bg-success' : 'bg-warning'}`}>
                      {claim.evidence[0]?.support_status.replaceAll('_', ' ') ?? 'unverified'}
                    </span>
                    {claim.logical_consistency_status === 'possible_conflict' && <span className="badge bg-danger">possible conflict</span>}
                  </div>
                  <p className="text-sm font-weight-bold mb-1">{claim.claim_text}</p>
                  <p className="text-xs text-secondary mb-0">{claim.evidence[0]?.explanation}</p>
                  {claim.evidence[0]?.evidence_json.ai_assessment && (
                    <p className="text-xs mt-2 mb-1"><strong>Grounded AI:</strong> {claim.evidence[0].evidence_json.ai_assessment.failure_mode.replaceAll('_', ' ')} · confidence {Math.round(claim.evidence[0].evidence_json.ai_assessment.confidence * 100)}%</p>
                  )}
                  {claim.evidence[0]?.evidence_json.ingested_paper_excerpts?.map((item) => (
                    <details className="mt-2" key={item.evidence_id}>
                      <summary className="text-xs font-weight-bold">Ingested evidence: {item.paper_title}</summary>
                      <p className="text-xs text-secondary mt-1 mb-0">{item.excerpt}</p>
                      <span className="text-xs text-secondary">Evidence ID: {item.evidence_id}</span>
                    </details>
                  ))}
                </div>
              ))}
            </div>
          </section>
        )}
        {props.canDecide && detail.item.status !== 'decided' && (
          <>
            <hr />
            <h3 className="h6">Expert Decision</h3>
            <textarea
              className="form-control mb-3"
              rows={3}
              aria-label="Decision comments"
              placeholder="Comments are required for reject or revision decisions"
              value={props.decisionForm.comments}
              onChange={(event) =>
                props.setDecisionForm({
                  ...props.decisionForm,
                  comments: event.target.value,
                })
              }
            />
            <div className="d-flex flex-wrap gap-2">
              <button
                className="btn bg-gradient-success mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('approve')}
              >
                Approve
              </button>
              <button
                className="btn bg-gradient-warning mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('revision_required')}
              >
                Revision
              </button>
              <button
                className="btn bg-gradient-danger mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('reject')}
              >
                Reject
              </button>
            </div>
          </>
        )}
        {detail.item.status === 'decided' && (
          <div className="alert alert-info mt-4 mb-0" role="status">
            This case has a final expert decision and is now read-only.
          </div>
        )}
        {detail.decisions.length > 0 && (
          <section className="mt-4" aria-labelledby="decision-history-heading">
            <h3 className="h6" id="decision-history-heading">Decision history</h3>
            {detail.decisions.map((decision) => (
              <div className="border-top py-3" key={decision.id}>
                <p className="text-sm font-weight-bold mb-1">
                  {decision.decision_type.replace('_', ' ')}
                  {decision.overrides_routing ? ' · routing overridden' : ''}
                </p>
                <p className="text-sm mb-0">{decision.comments}</p>
              </div>
            ))}
          </section>
        )}
      </div>
    </div>
  )
}
