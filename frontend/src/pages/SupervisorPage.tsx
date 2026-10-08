import type { ExpertDecisionPayload, ReviewQueueDetail, ReviewQueueSummary } from '../api/review'
import type { SubmissionDetail } from '../api/submissions'
import type { EvidenceWorkspace, SupervisorDashboard } from '../api/supervisors'
import { EmptyState } from '../components/EmptyState'
import { FlowRail } from '../components/FlowRail'
import { buildSubmissionFlow } from '../lib/submissionFlow'
import { EvidenceWorkspacePanel } from '../components/EvidenceWorkspacePanel'
import { PageHeader } from '../components/PageHeader'
import { ReviewDetailPanel } from '../components/ReviewDetailPanel'
import { VersionComparisonPanel } from '../components/VersionComparisonPanel'
import { ReviewQueueList } from '../components/ReviewQueueList'
import { DataTable, type DataTableColumn } from '../components/DataTable'
import { SupervisorDashboardPanel } from '../components/SupervisorDashboardPanel'
import type { Dispatch, SetStateAction } from 'react'

import type { DecisionFormState } from '../types'
import type { ThesisKnowledgeGraph } from '../api/secondBrain'
import { ThesisKnowledgeGraphPanel } from '../components/second-brain/ThesisKnowledgeGraphPanel'

export function SupervisorPage(props: {
  canDecide: boolean
  reviewQueue: ReviewQueueSummary[]
  supervisorSubmissions: SubmissionDetail[]
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: Dispatch<SetStateAction<DecisionFormState>>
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
  /** Re-reads the open case, so a recorded rubric correction shows immediately. */
  onReloadDetail?: () => void
  versionComparison: import('../api/versions').VersionComparison | null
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
        title="Your review workspace"
        copy="Start with a routed case. Check the evidence, then guide the student’s next step."
        aside={
          <p className="font-[family-name:var(--font-mono)] text-[0.75rem] uppercase tracking-[0.12em] text-[var(--text-2)]">
            {pending} waiting
            {high > 0 && <span className="text-[var(--conflict)]"> · {high} high risk</span>}
          </p>
        }
      />

      {/* Pick above, read below. Both lists are now tables carrying a search
          box, a page-size control and five columns, and neither fits in the
          narrow column they used to share. The queue leads because it is the
          work waiting on this supervisor; assigned submissions is the wider
          roster they browse. The open case's evidence fills the width beneath,
          which is more room than the old 8/12 column gave it. */}
      <div className="mb-5 flex flex-col gap-5">
        <ReviewQueueList
          items={props.reviewQueue}
          isLoading={props.isLoadingQueue}
          onRefresh={props.onRefreshQueue}
          onOpen={props.onOpenReview}
          openItemId={props.reviewDetail?.item.id ?? null}
        />
        <SupervisorSubmissionList
          items={props.supervisorSubmissions}
          isLoading={props.isLoadingSupervisorSubmissions}
          onRefresh={props.onLoadSupervisorSubmissions}
          onOpenEvidenceWorkspace={props.onOpenEvidenceWorkspace}
          onOpenThesisKnowledgeGraph={props.onOpenThesisKnowledgeGraph}
        />
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-12">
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
            <>
              <ReviewDetailPanel {...props} />
              {/* A repeated issue is the supervisor's clearest inattention
                  signal, and it only exists across versions. */}
              {props.versionComparison && (
                <div className="mt-4">
                  <VersionComparisonPanel
                    comparison={props.versionComparison}
                    audience="supervisor"
                  />
                </div>
              )}
            </>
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
  /* One supervisor carries many students and each student many submissions, so
     this list grows with the teaching load and was previously an unbounded
     scroll. Stage is sortable because "who is waiting on me" is the question a
     supervisor opens this screen with. */
  const columns: DataTableColumn<SubmissionDetail>[] = [
    {
      key: 'title',
      header: 'Thesis',
      value: (item) => item.title,
      render: (item) => (
        <div className="min-w-[16rem]">
          <p className="mb-0 font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
            {item.title}
          </p>
          <p className="mt-0.5 mb-0 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
            {item.programme ?? 'Programme not set'}
          </p>
        </div>
      ),
    },
    {
      key: 'student',
      header: 'Student',
      value: (item) => item.student_name,
      render: (item) => (
        <span className="text-[0.875rem] text-[var(--text-2)]">{item.student_name}</span>
      ),
    },
    {
      key: 'stage',
      header: 'Stage in cycle',
      // Sorted and searched on the stage label a supervisor can actually see,
      // not the raw status - otherwise typing what is on screen finds nothing.
      value: (item) => buildSubmissionFlow(item, []).definition.label,
      render: (item) => (
        <div className="min-w-[8.5rem]">
          <FlowRail stage={buildSubmissionFlow(item, []).stage} compact />
        </div>
      ),
    },
    {
      key: 'versions',
      header: 'Versions',
      align: 'right',
      value: (item) => item.versions.length,
      render: (item) => (
        <span className="font-[family-name:var(--font-mono)] text-[0.8125rem] text-[var(--text-2)]">
          v{Math.max(1, item.versions.length)}
          <span className="text-[var(--text-3)]">
            {' '}
            · {Math.max(0, item.versions.length - 1)} rev
          </span>
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Evidence',
      // No `value`: an action column is not something to sort or search by.
      render: (item) => (
        <div className="flex flex-wrap gap-2">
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
      ),
    },
  ]

  return (
    <DataTable
      title="Assigned submissions"
      caption="Every draft from the students assigned to you"
      columns={columns}
      rows={items}
      getRowId={(item) => item.id}
      isLoading={isLoading}
      searchPlaceholder="Search thesis or student"
      noMatchCopy="No assigned submission matches your search."
      emptyState={
        <EmptyState
          title="No students assigned yet"
          copy="An administrator links students to you before their drafts reach this list. Once linked, every version they submit appears here."
        />
      }
      actions={
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          onClick={onRefresh}
          disabled={isLoading}
          type="button"
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      }
    />
  )
}
