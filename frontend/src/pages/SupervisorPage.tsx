import type { ExpertDecisionPayload, ReviewQueueDetail, ReviewQueueSummary } from '../api/review'
import type { SubmissionDetail } from '../api/submissions'
import type { EvidenceWorkspace, SupervisorDashboard } from '../api/supervisors'
import { EmptyState } from '../components/EmptyState'
import { FlowRail } from '../components/FlowRail'
import { buildSubmissionFlow } from '../lib/submissionFlow'
import { EvidenceWorkspacePanel } from '../components/EvidenceWorkspacePanel'
import { PageHeader } from '../components/PageHeader'
import { ReviewDetailPanel } from '../components/ReviewDetailPanel'
import { ReviewQueueList } from '../components/ReviewQueueList'
import { SupervisorDashboardPanel } from '../components/SupervisorDashboardPanel'
import type { DecisionFormState } from '../types'
import type { ThesisKnowledgeGraph } from '../api/secondBrain'
import { ThesisKnowledgeGraphPanel } from '../components/second-brain/ThesisKnowledgeGraphPanel'

export function SupervisorPage(props: {
  canDecide: boolean
  reviewQueue: ReviewQueueSummary[]
  supervisorSubmissions: SubmissionDetail[]
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: (form: DecisionFormState) => void
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  dashboardMode: 'self' | 'lookup'
  setDashboardSupervisorId: (id: string) => void
  isLoadingQueue: boolean
  isSubmittingDecision: boolean
  isLoadingDashboard: boolean
  isLoadingSupervisorSubmissions: boolean
  evidenceWorkspace: EvidenceWorkspace | null
  isLoadingEvidenceWorkspace: boolean
  onRefreshQueue: () => void
  onOpenReview: (itemId: string) => void
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
  onLoadDashboard: () => void
  onLoadSupervisorSubmissions: () => void
  onOpenEvidenceWorkspace: (submissionId: string) => void
  onCloseEvidenceWorkspace: () => void
  thesisKnowledgeGraph: ThesisKnowledgeGraph | null
  isLoadingThesisKnowledgeGraph: boolean
  onOpenThesisKnowledgeGraph: (submissionId: string) => void
  onCloseThesisKnowledgeGraph: () => void
}) {
  const pending = props.reviewQueue.length
  const high = props.reviewQueue.filter((item) => item.risk_level === 'high').length

  return (
    <>
      <PageHeader
        eyebrow="Supervisor workspace"
        title="Review routed academic risk"
        copy="Inspect evidence, compare rubric and verification signals, and record decisions with comments."
        aside={
          <p className="font-[family-name:var(--font-mono)] text-[0.75rem] uppercase tracking-[0.12em] text-[var(--text-2)]">
            {pending} waiting
            {high > 0 && <span className="text-[var(--conflict)]"> · {high} high risk</span>}
          </p>
        }
      />

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left: what needs attention. Right: the evidence for whatever is open. */}
        <div className="flex flex-col gap-5 lg:col-span-4">
          <SupervisorSubmissionList
            items={props.supervisorSubmissions}
            isLoading={props.isLoadingSupervisorSubmissions}
            onRefresh={props.onLoadSupervisorSubmissions}
            onOpenEvidenceWorkspace={props.onOpenEvidenceWorkspace}
            onOpenThesisKnowledgeGraph={props.onOpenThesisKnowledgeGraph}
          />
          <ReviewQueueList
            items={props.reviewQueue}
            isLoading={props.isLoadingQueue}
            onRefresh={props.onRefreshQueue}
            onOpen={props.onOpenReview}
          />
        </div>

        <div className="lg:col-span-8">
          {props.thesisKnowledgeGraph || props.isLoadingThesisKnowledgeGraph ? (
            <ThesisKnowledgeGraphPanel
              graph={props.thesisKnowledgeGraph}
              isLoading={props.isLoadingThesisKnowledgeGraph}
              onClose={props.onCloseThesisKnowledgeGraph}
            />
          ) : props.evidenceWorkspace || props.isLoadingEvidenceWorkspace ? (
            <EvidenceWorkspacePanel
              workspace={props.evidenceWorkspace}
              isLoading={props.isLoadingEvidenceWorkspace}
              onClose={props.onCloseEvidenceWorkspace}
            />
          ) : (
            <ReviewDetailPanel {...props} />
          )}
        </div>
      </div>

      {/* Analytics is reference, not the review flow: it sits after the work,
          full width, instead of crowding the queue column. */}
      <div className="mt-8">
        <SupervisorDashboardPanel
          supervisorDashboard={props.supervisorDashboard}
          dashboardSupervisorId={props.dashboardSupervisorId}
          setDashboardSupervisorId={props.setDashboardSupervisorId}
          isLoadingDashboard={props.isLoadingDashboard}
          onLoadDashboard={props.onLoadDashboard}
          mode={props.dashboardMode}
        />
      </div>
    </>
  )
}

function SupervisorSubmissionList({
  items,
  isLoading,
  onRefresh,
  onOpenEvidenceWorkspace,
  onOpenThesisKnowledgeGraph,
}: {
  items: SubmissionDetail[]
  isLoading: boolean
  onRefresh: () => void
  onOpenEvidenceWorkspace: (submissionId: string) => void
  onOpenThesisKnowledgeGraph: (submissionId: string) => void
}) {
  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
          Assigned submissions
        </h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          onClick={onRefresh}
          disabled={isLoading}
          type="button"
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="No students assigned yet"
          copy="An administrator links students to you before their drafts reach this list. Once linked, every version they submit appears here."
        />
      ) : (
        <ul className="divide-y divide-[var(--line)]">
          {items.map((item) => (
            <li key={item.id} className="py-3 first:pt-0 last:pb-0">
              <p className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                {item.title}
              </p>
              <p className="mt-0.5 text-[0.8125rem] text-[var(--text-2)]">
                {item.student_name} · v{Math.max(1, item.versions.length)} ·{' '}
                {Math.max(0, item.versions.length - 1)} revision
                {item.versions.length === 2 ? '' : 's'}
              </p>
              {/* The same rail the student sees, so both sides describe the
                  draft's position in the loop with one vocabulary. Feedback
                  rounds are a per-student query and are not loaded here, so the
                  rail reports stage and revisions only. */}
              <div className="mt-2">
                <FlowRail stage={buildSubmissionFlow(item, []).stage} compact />
              </div>
              <div className="mt-2 flex flex-wrap gap-2">
                <button
                  className="btn btn-outline-dark btn-sm mb-0"
                  type="button"
                  onClick={() => onOpenEvidenceWorkspace(item.id)}
                >
                  Open evidence
                </button>
                <button
                  className="btn btn-outline-dark btn-sm mb-0"
                  type="button"
                  onClick={() => onOpenThesisKnowledgeGraph(item.id)}
                >
                  Relationship graph
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
