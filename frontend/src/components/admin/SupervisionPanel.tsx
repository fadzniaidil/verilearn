import { useState, type FormEvent } from 'react'

import {
  assignStudentToSupervisor,
  fetchStudentSupervisorAssignments,
  updateStudentSupervisorAssignment,
  type StudentSupervisorAssignment,
} from '../../api/admin'

/**
 * Who supervises a student, and which of them decides.
 *
 * A student cannot submit until they have a main supervisor, so this is the gate
 * on the whole cycle. It is built around one student at a time rather than a
 * cohort table: the question an admin actually arrives with is "who is
 * answerable for this person's work", and the answer has to include the retired
 * assignments, because decisions already recorded point back through them.
 *
 * Every refusal the API returns already names the step that works (promote
 * someone else, retire this one first), so those messages are shown verbatim
 * rather than being reworded into something vaguer.
 */
export function SupervisionPanel({ actorUsername }: { actorUsername?: string }) {
  const [studentUsername, setStudentUsername] = useState('')
  /** The student the loaded list belongs to, which is not the same as what is
   *  currently typed in the box - otherwise editing the input would silently
   *  relabel a list that still describes someone else. */
  const [loadedStudent, setLoadedStudent] = useState<string | null>(null)
  const [assignments, setAssignments] = useState<StudentSupervisorAssignment[]>([])

  const [supervisorUsername, setSupervisorUsername] = useState('')
  const [newRole, setNewRole] = useState<'auto' | 'main' | 'co'>('auto')

  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function load(username: string) {
    setBusy(true)
    setError(null)
    try {
      const rows = await fetchStudentSupervisorAssignments(username)
      setAssignments(rows)
      setLoadedStudent(username)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load assignments.')
      setAssignments([])
      setLoadedStudent(null)
    } finally {
      setBusy(false)
    }
  }

  async function lookUp(event: FormEvent) {
    event.preventDefault()
    setNotice(null)
    await load(studentUsername.trim())
  }

  async function addSupervisor(event: FormEvent) {
    event.preventDefault()
    if (!loadedStudent) return
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      const created = await assignStudentToSupervisor({
        student_username: loadedStudent,
        supervisor_username: supervisorUsername.trim(),
        assigned_by_username: actorUsername,
        ...(newRole === 'auto' ? {} : { role: newRole }),
      })
      setNotice(
        `${created.supervisor_name} added as ${
          created.role === 'main' ? 'main supervisor' : 'co-supervisor'
        }.`,
      )
      setSupervisorUsername('')
      setNewRole('auto')
      await load(loadedStudent)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not add the supervisor.')
      setBusy(false)
    }
  }

  async function change(
    assignment: StudentSupervisorAssignment,
    payload: { role?: 'main' | 'co'; is_active?: boolean },
    describe: string,
  ) {
    if (!loadedStudent) return
    setBusy(true)
    setError(null)
    setNotice(null)
    try {
      await updateStudentSupervisorAssignment(assignment.id, payload)
      setNotice(describe)
      await load(loadedStudent)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not change the assignment.')
      setBusy(false)
    }
  }

  const active = assignments.filter((a) => a.is_active)
  const retired = assignments.filter((a) => !a.is_active)
  const main = active.find((a) => a.role === 'main')

  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]">
      <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
        Supervision
      </h2>
      <p className="mt-1 mb-4 text-[0.875rem] text-[var(--text-2)]">
        A student needs one main supervisor before they can submit. Co-supervisors
        read the same evidence and comment, but only the main supervisor records a
        decision. Use the usernames people sign in with.
      </p>

      <form className="mb-4 flex flex-wrap items-end gap-3" onSubmit={lookUp}>
        <div className="grow">
          <label className="form-label" htmlFor="supervision-student-username">
            Student username
          </label>
          <input
            id="supervision-student-username"
            className="form-control mb-0"
            value={studentUsername}
            onChange={(event) => setStudentUsername(event.target.value)}
          />
        </div>
        <button
          className="btn btn-outline-dark mb-0"
          disabled={busy || studentUsername.trim().length === 0}
        >
          {busy ? 'Working...' : 'Look up'}
        </button>
      </form>

      {error && (
        <p className="mb-3 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] p-3 text-[0.8125rem] text-[var(--text)]" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]" role="status">
          {notice}
        </p>
      )}

      {loadedStudent && (
        <>
          <h3 className="h6 mb-1">{loadedStudent}</h3>
          {!main && (
            /* Stated plainly, because it is the reason their submissions will be
               refused - not a styling nicety. */
            <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]">
              No main supervisor. This student cannot create a submission until one
              is assigned.
            </p>
          )}

          {active.length === 0 ? (
            <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]">
              No active supervisors.
            </p>
          ) : (
            <ul className="mb-4 flex flex-col gap-2">
              {active.map((assignment) => (
                <li
                  key={assignment.id}
                  className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] p-3"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="mb-0 text-[0.9375rem] font-semibold text-[var(--text)]">
                      {assignment.supervisor_name}{' '}
                      <span className="font-normal text-[var(--text-2)]">
                        {assignment.supervisor_username}
                      </span>
                    </p>
                    <span className="rounded-[var(--r-pill)] bg-[var(--signal-bg)] px-3 py-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.08em] text-[var(--signal)]">
                      {assignment.role === 'main' ? 'Main · decides' : 'Co · advises'}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {assignment.role === 'co' && (
                      <button
                        type="button"
                        className="btn btn-outline-dark btn-sm mb-0"
                        disabled={busy}
                        onClick={() =>
                          void change(
                            assignment,
                            { role: 'main' },
                            main
                              ? `${assignment.supervisor_name} is now main supervisor; ${main.supervisor_name} became co-supervisor.`
                              : `${assignment.supervisor_name} is now main supervisor.`,
                          )
                        }
                      >
                        {/* Says what it does to the other person too: promotion
                            is the only action here that changes two rows. */}
                        {main ? 'Promote to main (demotes current)' : 'Promote to main'}
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn-outline-dark btn-sm mb-0"
                      disabled={busy}
                      onClick={() =>
                        void change(
                          assignment,
                          { is_active: false },
                          `${assignment.supervisor_name} retired from this student.`,
                        )
                      }
                    >
                      Retire
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}

          <form className="mb-4 flex flex-wrap items-end gap-3 border-t border-[var(--line)] pt-4" onSubmit={addSupervisor}>
            <div className="grow">
              <label className="form-label" htmlFor="supervision-supervisor-username">
                Add a supervisor
              </label>
              <input
                id="supervision-supervisor-username"
                className="form-control mb-0"
                placeholder="Supervisor username"
                value={supervisorUsername}
                onChange={(event) => setSupervisorUsername(event.target.value)}
              />
            </div>
            <div>
              <label className="form-label" htmlFor="supervision-new-role">
                Role
              </label>
              <select
                id="supervision-new-role"
                className="form-control mb-0"
                value={newRole}
                onChange={(event) =>
                  setNewRole(event.target.value as 'auto' | 'main' | 'co')
                }
              >
                {/* Auto is the default because it is the safe one: it fills an
                    empty main seat and otherwise adds an adviser, so adding
                    someone can never displace the person who decides. */}
                <option value="auto">Auto</option>
                <option value="main">Main</option>
                <option value="co">Co-supervisor</option>
              </select>
            </div>
            <button
              className="btn bg-gradient-primary mb-0"
              disabled={busy || supervisorUsername.trim().length === 0}
            >
              Add
            </button>
          </form>

          {retired.length > 0 && (
            <details className="border-t border-[var(--line)] pt-4">
              <summary className="cursor-pointer text-[0.875rem] font-semibold text-[var(--text)]">
                Retired assignments ({retired.length})
              </summary>
              {/* Kept, not deleted: decisions already recorded point back through
                  these rows, so they are the record of who was answerable when. */}
              <ul className="mt-3 flex flex-col gap-2">
                {retired.map((assignment) => (
                  <li
                    key={assignment.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--r-sm)] border border-[var(--line)] p-3"
                  >
                    <span className="text-[0.875rem] text-[var(--text-2)]">
                      {assignment.supervisor_name} · was{' '}
                      {assignment.role === 'main' ? 'main' : 'co-supervisor'}
                    </span>
                    <button
                      type="button"
                      className="btn btn-outline-dark btn-sm mb-0"
                      disabled={busy}
                      onClick={() =>
                        void change(
                          assignment,
                          { is_active: true, role: main ? 'co' : 'main' },
                          `${assignment.supervisor_name} restored.`,
                        )
                      }
                    >
                      {/* Restores as co when the seat is taken, so reinstating
                          someone never quietly unseats the current decider. */}
                      Restore as {main ? 'co-supervisor' : 'main'}
                    </button>
                  </li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
    </section>
  )
}
