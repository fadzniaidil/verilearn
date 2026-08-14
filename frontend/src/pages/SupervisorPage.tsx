import type { ExpertDecisionPayload, ReviewQueueDetail, ReviewQueueSummary } from '../api/review'
import type { SubmissionDetail } from '../api/submissions'
import type { SupervisorDashboard } from '../api/supervisors'
import { PageIntro } from '../components/PageIntro'
import { ReviewDetailPanel } from '../components/ReviewDetailPanel'
import { ReviewQueueList } from '../components/ReviewQueueList'
import { SupervisorDashboardPanel } from '../components/SupervisorDashboardPanel'
import type { DecisionFormState } from '../types'

export function SupervisorPage(props: {
  canDecide: boolean
  reviewQueue: ReviewQueueSummary[]
  supervisorSubmissions: SubmissionDetail[]
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: (form: DecisionFormState) => void
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingQueue: boolean
  isSubmittingDecision: boolean
  isLoadingDashboard: boolean
  isLoadingSupervisorSubmissions: boolean
  onRefreshQueue: () => void
  onOpenReview: (itemId: string) => void
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
  onLoadDashboard: () => void
  onLoadSupervisorSubmissions: () => void
}) {
  return (
    <>
      <PageIntro
        eyebrow="Supervisor workspace"
        title="Review routed academic risk"
        copy="Inspect evidence, compare rubric and verification signals, and record expert decisions with comments."
      />
      <div className="row g-4">
        <div className="col-lg-4">
          <SupervisorSubmissionList
            items={props.supervisorSubmissions}
            isLoading={props.isLoadingSupervisorSubmissions}
            onRefresh={props.onLoadSupervisorSubmissions}
          />
          <ReviewQueueList
            items={props.reviewQueue}
            isLoading={props.isLoadingQueue}
            onRefresh={props.onRefreshQueue}
            onOpen={props.onOpenReview}
          />
          <SupervisorDashboardPanel {...props} />
        </div>
        <div className="col-lg-8">
          <ReviewDetailPanel {...props} />
        </div>
      </div>
    </>
  )
}

function SupervisorSubmissionList({
  items,
  isLoading,
  onRefresh,
}: {
  items: SubmissionDetail[]
  isLoading: boolean
  onRefresh: () => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex justify-content-between align-items-center">
        <h2 className="h5 mb-0">Assigned Submissions</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          onClick={onRefresh}
          disabled={isLoading}
          type="button"
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body">
        {items.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No submissions have been assigned to you yet.
          </p>
        ) : (
          items.map((item) => (
            <div className="submission-list-item" key={item.id}>
              <span>
                <strong>{item.title}</strong>
                <small>
                  {item.student_name} · {item.status} · {item.versions.length}{' '}
                  version{item.versions.length === 1 ? '' : 's'}
                </small>
              </span>
              <span className="badge bg-gradient-secondary">{item.status}</span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
