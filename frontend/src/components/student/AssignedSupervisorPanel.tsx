import type { AssignedSupervisor } from '../../api/students'

export function AssignedSupervisorPanel({
  assignedSupervisors,
  isLoadingAssignedSupervisors,
  onLoadAssignedSupervisors,
}: {
  assignedSupervisors: AssignedSupervisor[]
  isLoadingAssignedSupervisors: boolean
  onLoadAssignedSupervisors: () => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">Supervisor</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadAssignedSupervisors}
          disabled={isLoadingAssignedSupervisors}
        >
          {isLoadingAssignedSupervisors ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body pt-2">
        {assignedSupervisors.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No active supervisor assignment loaded yet. Ask an admin to assign a
            supervisor before submitting.
          </p>
        ) : (
          assignedSupervisors.map((supervisor) => (
            <div
              className="assigned-supervisor assigned-supervisor-compact"
              key={supervisor.assignment_id}
            >
              <div>
                <p className="text-sm font-weight-bold mb-1">
                  {supervisor.supervisor_name}
                </p>
                <p className="text-xs text-secondary mb-0">
                  {supervisor.supervisor_email}
                </p>
              </div>
              <span className="badge bg-gradient-success">active</span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
