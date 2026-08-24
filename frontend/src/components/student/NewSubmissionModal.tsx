import type { FormEvent } from 'react'

import type { AssignedSupervisor } from '../../api/students'
import { Modal } from '../Modal'
import type { FormState } from '../../types'

const fieldClass =
  'mt-1 w-full rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[0.9375rem] text-[var(--text)] transition-colors duration-[var(--dur)] focus:border-[var(--signal)] focus:outline-none focus:ring-2 focus:ring-[var(--signal-bg)]'

const labelClass =
  'block font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text)]'

/**
 * Starting a thesis is a short, one-off form, so it opens over the workspace
 * instead of pushing the submission ledger down the page. Supervisor fields are
 * prefilled from the assignment when one exists — the backend needs a
 * supervisor before it accepts the submission, and a student should not have to
 * retype a name the system already knows.
 */
export function NewSubmissionModal({
  open,
  form,
  setForm,
  assignedSupervisors,
  isCreating,
  onClose,
  onSubmit,
}: {
  open: boolean
  form: FormState
  setForm: (form: FormState) => void
  assignedSupervisors: AssignedSupervisor[]
  isCreating: boolean
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}) {
  const assignedSupervisor = assignedSupervisors[0] ?? null

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="New thesis submission"
      description="This creates the submission record only. You upload the first draft file straight after, which becomes version 1 of an auditable version history."
      labelledBy="new-submission-title"
    >
      <form id="new-submission-form" onSubmit={onSubmit}>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className={labelClass} htmlFor="submission-title">
              Thesis title
            </label>
            <input
              id="submission-title"
              required
              className={fieldClass}
              placeholder="A Human-in-the-Loop Framework for..."
              value={form.title}
              onChange={(event) => setForm({ ...form, title: event.target.value })}
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="submission-student-name">
              Student name
            </label>
            <input
              id="submission-student-name"
              required
              className={fieldClass}
              value={form.student_name}
              onChange={(event) => setForm({ ...form, student_name: event.target.value })}
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="submission-student-email">
              Student email
            </label>
            <input
              id="submission-student-email"
              required
              type="email"
              className={fieldClass}
              value={form.student_email}
              onChange={(event) => setForm({ ...form, student_email: event.target.value })}
            />
          </div>
          <div className="sm:col-span-2">
            <label className={labelClass} htmlFor="submission-programme">
              Programme <span className="font-normal text-[var(--text-3)]">(optional)</span>
            </label>
            <input
              id="submission-programme"
              className={fieldClass}
              placeholder="BSc Computer Science"
              value={form.programme}
              onChange={(event) => setForm({ ...form, programme: event.target.value })}
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="submission-supervisor-name">
              Supervisor name
            </label>
            <input
              id="submission-supervisor-name"
              className={fieldClass}
              value={form.supervisor_name}
              onChange={(event) => setForm({ ...form, supervisor_name: event.target.value })}
            />
          </div>
          <div>
            <label className={labelClass} htmlFor="submission-supervisor-email">
              Supervisor email
            </label>
            <input
              id="submission-supervisor-email"
              type="email"
              className={fieldClass}
              value={form.supervisor_email}
              onChange={(event) => setForm({ ...form, supervisor_email: event.target.value })}
            />
          </div>
        </div>

        <p className="mt-4 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] px-3.5 py-3 text-[0.8125rem] leading-relaxed text-[var(--text-2)]">
          {assignedSupervisor
            ? `Prefilled from your assignment: ${assignedSupervisor.supervisor_name} (${assignedSupervisor.supervisor_email}). Change it only if you were reassigned.`
            : 'No supervisor is assigned to you yet. Enter your supervisor’s details, or ask the coordinator to create the assignment first — the submission is rejected without one.'}
        </p>

        <div className="mt-5 flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-4 py-2 font-[family-name:var(--font-ui)] text-[0.875rem] font-semibold text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)]"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={isCreating}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--ink-800)] bg-[var(--ink-800)] px-4 py-2 font-[family-name:var(--font-ui)] text-[0.875rem] font-semibold text-[var(--text-inverse)] transition-opacity duration-[var(--dur)] hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isCreating ? 'Creating…' : 'Create submission'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
