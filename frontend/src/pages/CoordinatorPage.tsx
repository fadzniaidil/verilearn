import type { SupervisorDashboard } from '../api/supervisors'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatTile } from '../components/StatTile'
import { SupervisorDashboardPanel } from '../components/SupervisorDashboardPanel'

/**
 * Programme oversight. A coordinator tracks coverage and workload; they never
 * decide an academic case, so nothing on this screen offers a decision control.
 */
export function CoordinatorPage(props: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  dashboardMode: 'self' | 'lookup'
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
}) {
  const trend = (label: string) =>
    props.supervisorDashboard?.risk_trends.find((item) => item.label === label)?.count ?? 0

  const loaded = Boolean(props.supervisorDashboard)

  return (
    <>
      <PageHeader
        eyebrow="Coordinator workspace"
        title="Monitor programme review health"
        copy="Track review workload and risk spread across supervisors. Academic decisions stay with the reviewers who hold them."
      />

      <section className="mb-6">
        <h3 className="mb-3 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
          Risk spread
        </h3>
        {loaded ? (
          <div className="grid gap-4 sm:grid-cols-3">
            <StatTile label="High risk" value={String(trend('high'))} hint="prioritised" empty={trend('high') === 0} />
            <StatTile label="Medium risk" value={String(trend('medium'))} hint="routed to review" empty={trend('medium') === 0} />
            <StatTile label="Low risk" value={String(trend('low'))} hint="auto-approved when confident" empty={trend('low') === 0} />
          </div>
        ) : (
          <EmptyState
            title="No programme figures yet"
            copy="Load a supervisor record below to see how risk is distributed across their assigned submissions."
          />
        )}
      </section>

      <SupervisorDashboardPanel
        supervisorDashboard={props.supervisorDashboard}
        dashboardSupervisorId={props.dashboardSupervisorId}
        setDashboardSupervisorId={props.setDashboardSupervisorId}
        isLoadingDashboard={props.isLoadingDashboard}
        onLoadDashboard={props.onLoadDashboard}
        mode={props.dashboardMode}
      />
    </>
  )
}
