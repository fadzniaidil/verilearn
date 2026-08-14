import { PageIntro } from '../components/PageIntro'
import { Metric } from '../components/Metric'
import { SupervisorDashboardPanel } from '../components/SupervisorDashboardPanel'
import type { SupervisorDashboard } from '../api/supervisors'

export function CoordinatorPage(props: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
}) {
  return (
    <>
      <PageIntro
        eyebrow="Coordinator workspace"
        title="Monitor programme review health"
        copy="Track review workload and risk trends while leaving academic decisions with authorized reviewers."
      />
      <div className="row g-4">
        <div className="col-lg-5">
          <SupervisorDashboardPanel {...props} />
        </div>
        <div className="col-lg-7">
          <div className="card">
            <div className="card-header pb-0">
              <h2 className="h5">Programme Oversight</h2>
            </div>
            <div className="card-body">
              <p className="text-sm text-secondary">
                Coordinators can monitor workload and audit coverage without making
                academic decisions on flagged submissions.
              </p>
              {props.supervisorDashboard ? (
                <div className="row g-3">
                  <div className="col-md-4">
                    <Metric
                      label="High risk"
                      value={String(
                        props.supervisorDashboard.risk_trends.find(
                          (item) => item.label === 'high',
                        )?.count ?? 0,
                      )}
                    />
                  </div>
                  <div className="col-md-4">
                    <Metric
                      label="Medium risk"
                      value={String(
                        props.supervisorDashboard.risk_trends.find(
                          (item) => item.label === 'medium',
                        )?.count ?? 0,
                      )}
                    />
                  </div>
                  <div className="col-md-4">
                    <Metric
                      label="Low risk"
                      value={String(
                        props.supervisorDashboard.risk_trends.find(
                          (item) => item.label === 'low',
                        )?.count ?? 0,
                      )}
                    />
                  </div>
                </div>
              ) : (
                <p className="text-sm mb-0">
                  Load a supervisor dashboard to inspect programme signals.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
