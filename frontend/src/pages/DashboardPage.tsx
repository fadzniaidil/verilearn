import type { AuthSession } from '../api/auth'
import type { ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../api/submissions'
import { getRoleOption, roleLabels } from '../constants/roles'
import { formatPermission } from '../lib/format'

export function DashboardPage({
  session,
  submission,
  latestAnalysis,
  scoringResult,
  queueStats,
}: {
  session: AuthSession
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  queueStats: { pending: number; high: number; medium: number }
}) {
  return (
    <div className="row g-4">
      <div className="col-12">
        <div className="page-hero">
          <div>
            <p className="text-xs text-uppercase text-secondary font-weight-bold mb-1">
              Role dashboard
            </p>
            <h2 className="h3 mb-2">{roleLabels[session.user.role]}</h2>
            <p className="text-sm text-secondary mb-0">
              Permissions are scoped by role. AI checks can support routing, but
              uncertain and risky academic cases remain in human review.
            </p>
          </div>
          <span className={`role-mark ${getRoleOption(session.user.role).accent}`}>
            {getRoleOption(session.user.role).initials}
          </span>
        </div>
      </div>
      {[
        ['Current submission', submission?.status ?? 'None'],
        ['Latest analysis', latestAnalysis?.status ?? 'Not run'],
        [
          'Rubric score',
          scoringResult ? `${scoringResult.rubric_score.total_score}/20` : 'None',
        ],
        ['Pending reviews', String(queueStats.pending)],
      ].map(([label, value]) => (
        <div className="col-md-3" key={label}>
          <div className="card metric-card">
            <div className="card-body">
              <p className="text-sm text-secondary mb-1">{label}</p>
              <h3 className="h4 mb-0">{value}</h3>
            </div>
          </div>
        </div>
      ))}
      <div className="col-lg-7">
        <div className="card h-100">
          <div className="card-header pb-0">
            <h3 className="h6">Permissions</h3>
          </div>
          <div className="card-body pt-3">
            <div className="d-flex flex-wrap gap-2">
              {session.permissions.map((permission) => (
                <span className="badge bg-gradient-secondary" key={permission}>
                  {formatPermission(permission)}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
      <div className="col-lg-5">
        <div className="card h-100">
          <div className="card-header pb-0">
            <h3 className="h6">Review pressure</h3>
          </div>
          <div className="card-body pt-3">
            <p className="text-sm mb-2">High risk: {queueStats.high}</p>
            <p className="text-sm mb-0">Medium risk: {queueStats.medium}</p>
          </div>
        </div>
      </div>
    </div>
  )
}
