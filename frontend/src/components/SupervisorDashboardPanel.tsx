import type { SupervisorDashboard } from '../api/supervisors'
import { EmptyState } from './EmptyState'
import { StatTile } from './StatTile'

/**
 * Review analytics, shared by the supervisor and coordinator screens.
 *
 * The two roles ask different questions of the same data, so the control
 * changes with them. A supervisor is asking about their own workload — the
 * system already knows who they are, so it loads their figures and offers no
 * identifier field. A coordinator is asking about someone else's, so they get
 * a lookup. Nobody is ever asked to type their own ID.
 */
export function SupervisorDashboardPanel({
  supervisorDashboard,
  dashboardSupervisorId,
  setDashboardSupervisorId,
  isLoadingDashboard,
  onLoadDashboard,
  mode = 'self',
}: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
  mode?: 'self' | 'lookup'
}) {
  const outcomes = supervisorDashboard?.decision_outcomes ?? []
  const confidence = supervisorDashboard?.confidence_by_decision ?? []
  const issues = supervisorDashboard?.common_issues ?? []

  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
          {mode === 'self' ? 'Your review record' : 'Supervisor record'}
        </h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadDashboard}
          disabled={isLoadingDashboard}
        >
          {isLoadingDashboard ? 'Loading...' : supervisorDashboard ? 'Refresh' : 'Load'}
        </button>
      </div>

      {mode === 'lookup' && (
        <div className="mb-4">
          <label className="form-label" htmlFor="dashboard-supervisor-id">
            Supervisor ID
          </label>
          <input
            id="dashboard-supervisor-id"
            className="form-control"
            placeholder="Paste a supervisor ID to inspect their workload"
            value={dashboardSupervisorId}
            onChange={(event) => setDashboardSupervisorId(event.target.value)}
          />
        </div>
      )}

      {!supervisorDashboard ? (
        <EmptyState
          title="No figures loaded"
          copy={
            mode === 'self'
              ? 'Load your record to see assigned submissions, decisions recorded, and the citation issues that keep coming back.'
              : 'Enter a supervisor ID and load their record to compare workload and review coverage across the programme.'
          }
        />
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <StatTile
              label="Assigned"
              value={String(supervisorDashboard.assigned_submission_count)}
              hint="submissions"
              empty={supervisorDashboard.assigned_submission_count === 0}
            />
            <StatTile
              label="Pending review"
              value={String(supervisorDashboard.pending_review_count)}
              hint="cases"
              empty={supervisorDashboard.pending_review_count === 0}
            />
            <StatTile
              label="Decisions recorded"
              value={String(supervisorDashboard.completed_decision_count)}
              hint="all time"
              empty={supervisorDashboard.completed_decision_count === 0}
            />
          </div>

          <BreakdownList
            heading="Decisions by outcome"
            empty="No decisions recorded yet."
            rows={outcomes.map((outcome) => ({
              key: outcome.label,
              label: outcome.label.replaceAll('_', ' '),
              value: String(outcome.count),
            }))}
          />
          <BreakdownList
            heading="Average confidence"
            empty="No confidence figures yet."
            rows={confidence.map((row) => ({
              key: row.decision_type,
              label: row.decision_type.replaceAll('_', ' '),
              value: `${Math.round(row.average_confidence * 100)}% · ${row.count}`,
            }))}
          />
          <BreakdownList
            heading="Repeated citation issues"
            empty="No issue has repeated across submissions yet."
            rows={issues.map((issue) => ({
              key: issue.issue,
              label: issue.issue,
              value: String(issue.count),
            }))}
          />
        </>
      )}
    </section>
  )
}

/** A labelled figure list. Rows align on the number so a column of counts scans. */
function BreakdownList({
  heading,
  rows,
  empty,
}: {
  heading: string
  rows: { key: string; label: string; value: string }[]
  empty: string
}) {
  return (
    <div className="mt-5">
      <h3 className="mb-2 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
        {heading}
      </h3>
      {rows.length === 0 ? (
        <p className="text-[0.875rem] text-[var(--text-3)]">{empty}</p>
      ) : (
        <dl className="divide-y divide-[var(--line)] border-t border-[var(--line)]">
          {rows.map((row) => (
            <div key={row.key} className="flex items-baseline justify-between gap-4 py-2">
              <dt className="text-[0.875rem] capitalize text-[var(--text-2)]">{row.label}</dt>
              <dd className="font-[family-name:var(--font-mono)] text-[0.875rem] font-semibold text-[var(--text)]">
                {row.value}
              </dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  )
}
