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
          </div>
        )}
      </div>
    </div>
  )
}
