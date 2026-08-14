import type { ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../../api/submissions'
import { RiskBadge } from '../RiskBadge'

export function SubmissionStatusSummary({
  submission,
  latestAnalysis,
  scoringResult,
  feedbackCount,
}: {
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  feedbackCount: number
}) {
  const latestVersion = submission?.versions.at(-1) ?? null

  return (
    <div className="card mt-4">
      <div className="card-header card-heading">
        <h2 className="h5 mb-0">Status Summary</h2>
      </div>
      <div className="card-body pt-2">
        {!submission ? (
          <p className="text-sm text-secondary mb-0">
            No submission yet. Create your first thesis submission to begin verification.
          </p>
        ) : (
          <div className="row g-3">
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Submission</p>
                <strong>{submission.status}</strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Latest version</p>
                <strong>{latestVersion ? `v${latestVersion.version_number}` : 'None'}</strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Risk</p>
                <strong>
                  {scoringResult ? `${scoringResult.risk_assessment.risk_level}` : 'Pending'}
                </strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Feedback</p>
                <strong>{feedbackCount > 0 ? `${feedbackCount} item` : 'Pending'}</strong>
              </div>
            </div>
            {latestAnalysis && (
              <div className="col-12">
                <p className="text-sm text-secondary mb-0">
                  Analysis found {latestAnalysis.citation_count} citations and{' '}
                  {latestAnalysis.reference_count} references. Automated checks support review
                  and do not replace supervisor judgement.
                </p>
              </div>
            )}
            {scoringResult && (
              <div className="col-12">
                <div className="d-flex flex-wrap align-items-center gap-2">
                  <span className="badge bg-gradient-secondary">
                    {scoringResult.rubric_score.total_score}/20 rubric score
                  </span>
                  <RiskBadge level={scoringResult.risk_assessment.risk_level} />
                  <span className="badge bg-gradient-info">
                    {scoringResult.risk_assessment.routing_decision.replaceAll('_', ' ')}
                  </span>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
