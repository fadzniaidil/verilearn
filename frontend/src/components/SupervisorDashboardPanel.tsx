import type { SupervisorDashboard } from '../api/supervisors'
import { Metric } from './Metric'

/** Shared analytics widget used on the supervisor and coordinator pages. */
export function SupervisorDashboardPanel(props: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
}) {
  return (
    <div className="card mt-4">
      <div className="card-header card-heading">
        <h2 className="h5">Supervisor Analytics</h2>
      </div>
      <div className="card-body">
        <input
          className="form-control mb-3"
          placeholder="Supervisor ID"
          aria-label="Supervisor ID"
          value={props.dashboardSupervisorId}
          onChange={(event) => props.setDashboardSupervisorId(event.target.value)}
        />
        <button
          className="btn btn-outline-dark btn-sm"
          type="button"
          onClick={props.onLoadDashboard}
          disabled={props.isLoadingDashboard}
        >
          {props.isLoadingDashboard ? 'Loading...' : 'Load dashboard'}
        </button>
        {props.supervisorDashboard && (
          <div className="mt-3">
            <Metric
              label="Assigned submissions"
              value={String(props.supervisorDashboard.assigned_submission_count)}
            />
            <Metric
              label="Pending review"
              value={String(props.supervisorDashboard.pending_review_count)}
            />
            <Metric
              label="Completed decisions"
              value={String(props.supervisorDashboard.completed_decision_count)}
            />
            <h3 className="h6 mt-4">Expert outcomes</h3>
            {props.supervisorDashboard.decision_outcomes.length === 0 ? (
              <p className="text-sm text-secondary">No expert outcomes recorded yet.</p>
            ) : (
              props.supervisorDashboard.decision_outcomes.map((outcome) => (
                <p className="text-sm mb-1" key={outcome.label}>
                  {outcome.label.replace('_', ' ')}: {outcome.count}
                </p>
              ))
            )}
            <h3 className="h6 mt-4">Confidence by outcome</h3>
            {props.supervisorDashboard.confidence_by_decision.map((outcome) => (
              <p className="text-sm mb-1" key={outcome.decision_type}>
                {outcome.decision_type.replace('_', ' ')}: {Math.round(outcome.average_confidence * 100)}%
                {' '}({outcome.count})
              </p>
            ))}
            <h3 className="h6 mt-4">Common citation issues</h3>
            {props.supervisorDashboard.common_issues.length === 0 ? (
              <p className="text-sm text-secondary mb-0">No repeated issues detected yet.</p>
            ) : (
              props.supervisorDashboard.common_issues.map((issue) => (
                <p className="text-sm mb-1" key={issue.issue}>{issue.issue}: {issue.count}</p>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  )
}
