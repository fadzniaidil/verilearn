import type { FormEvent } from 'react'

import type { AuthSession } from '../api/auth'
import { PageIntro } from '../components/PageIntro'
import { formatPermission } from '../lib/format'
import type { AssignmentFormState } from '../types'

export function AdminPage({
  session,
  assignmentForm,
  setAssignmentForm,
  isAssigningSupervisor,
  onAssignStudentSupervisor,
}: {
  session: AuthSession
  assignmentForm: AssignmentFormState
  setAssignmentForm: (form: AssignmentFormState) => void
  isAssigningSupervisor: boolean
  onAssignStudentSupervisor: (event: FormEvent<HTMLFormElement>) => void
}) {
  const matrix = [
    ['Student', 'Submission upload, analysis run, feedback view'],
    ['Supervisor', 'Queue review, expert decisions, supervisor dashboard'],
    ['Admin', 'Role and permission governance, settings, audit views'],
    ['Examiner', 'Read-only evidence inspection and rubric review'],
    ['Programme Coordinator', 'Programme reports and workload visibility'],
  ]

  return (
    <>
      <PageIntro
        eyebrow="Admin workspace"
        title="Govern access and auditability"
        copy="Manage role boundaries, assign students to supervisors, and keep supervision accountable before submissions begin."
      />
      <div className="row g-4">
        <div className="col-lg-8">
          <div className="card">
            <div className="card-header card-heading">
              <h2 className="h5">Role and Permission Matrix</h2>
            </div>
            <div className="table-responsive">
              <table className="table align-items-center mb-0">
                <thead>
                  <tr>
                    <th>Role</th>
                    <th>Access</th>
                  </tr>
                </thead>
                <tbody>
                  {matrix.map(([role, access]) => (
                    <tr key={role}>
                      <td className="text-sm font-weight-bold">{role}</td>
                      <td className="text-sm text-secondary">{access}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
        <div className="col-lg-4">
          <div className="card">
            <div className="card-body">
              <h2 className="h5">Admin Session</h2>
              <p className="text-sm text-secondary mb-3">{session.user.email}</p>
              <div className="d-flex flex-wrap gap-2">
                {session.permissions.map((permission) => (
                  <span className="badge bg-gradient-secondary" key={permission}>
                    {formatPermission(permission)}
                  </span>
                ))}
              </div>
            </div>
          </div>
          <div className="card mt-4">
            <div className="card-header card-heading">
              <h2 className="h5">Assign Supervisor</h2>
            </div>
            <div className="card-body">
              <form onSubmit={onAssignStudentSupervisor}>
                <label className="form-label" htmlFor="assign-student-username">
                  Student username
                </label>
                <input
                  id="assign-student-username"
                  className="form-control mb-3"
                  value={assignmentForm.student_username}
                  onChange={(event) =>
                    setAssignmentForm({
                      ...assignmentForm,
                      student_username: event.target.value,
                    })
                  }
                />
                <label className="form-label" htmlFor="assign-supervisor-username">
                  Supervisor username
                </label>
                <input
                  id="assign-supervisor-username"
                  className="form-control mb-3"
                  value={assignmentForm.supervisor_username}
                  onChange={(event) =>
                    setAssignmentForm({
                      ...assignmentForm,
                      supervisor_username: event.target.value,
                    })
                  }
                />
                <button
                  className="btn bg-gradient-primary mb-0 w-100"
                  disabled={isAssigningSupervisor}
                >
                  {isAssigningSupervisor ? 'Assigning...' : 'Assign student'}
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
