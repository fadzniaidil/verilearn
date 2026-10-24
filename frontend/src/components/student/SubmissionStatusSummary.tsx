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
  const items = [
    { label: 'Submission', value: submission?.status.replaceAll('_', ' ') ?? 'Not started' },
    { label: 'Latest draft', value: latestVersion ? `Version ${latestVersion.version_number}` : 'No draft yet' },
    { label: 'Risk assessment', value: scoringResult?.risk_assessment.risk_level.replaceAll('_', ' ') ?? 'Pending' },
    { label: 'Feedback', value: feedbackCount > 0 ? `${feedbackCount} item${feedbackCount === 1 ? '' : 's'}` : 'Pending' },
  ]

  return (
    <section className="student-summary" aria-labelledby="student-summary-heading">
      <header className="student-panel-header">
        <div>
          <h2 id="student-summary-heading">At a glance</h2>
          <p>The latest recorded state of this draft.</p>
        </div>
      </header>
      <dl className="student-summary-grid">
        {items.map((item) => (
          <div key={item.label}>
            <dt>{item.label}</dt>
            <dd>{item.value}</dd>
          </div>
        ))}
      </dl>
      {(latestAnalysis || scoringResult) && (
        <div className="student-summary-evidence">
          {latestAnalysis && (
            <p>
              The check found <strong>{latestAnalysis.citation_count} citations</strong> and{' '}
              <strong>{latestAnalysis.reference_count} references</strong>. Automated checks help
              prioritize review; your supervisor makes the academic decision.
            </p>
          )}
          {scoringResult && (
            <div className="student-summary-signals">
              <span>{scoringResult.rubric_score.total_score}/20 rubric score</span>
              <RiskBadge level={scoringResult.risk_assessment.risk_level} />
              <span>{scoringResult.risk_assessment.routing_decision.replaceAll('_', ' ')}</span>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
