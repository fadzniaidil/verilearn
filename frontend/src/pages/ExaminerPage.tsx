import type { ReviewQueueDetail, ReviewQueueSummary } from '../api/review'
import { PageHeader } from '../components/PageHeader'
import { ReviewDetailPanel } from '../components/ReviewDetailPanel'
import { ReviewQueueList } from '../components/ReviewQueueList'
import { initialDecisionForm } from '../types'
import type { ThesisKnowledgeGraph } from '../api/secondBrain'
import { ThesisKnowledgeGraphPanel } from '../components/second-brain/ThesisKnowledgeGraphPanel'

export function ExaminerPage(props: {
  reviewQueue: ReviewQueueSummary[]
  reviewDetail: ReviewQueueDetail | null
  isLoadingQueue: boolean
  onRefreshQueue: () => void
  onOpenReview: (itemId: string) => void
  thesisKnowledgeGraph: ThesisKnowledgeGraph | null
  isLoadingThesisKnowledgeGraph: boolean
  onCloseThesisKnowledgeGraph: () => void
}) {
  return (
    <>
      <PageHeader
        eyebrow="Examiner workspace"
        title="Inspect evidence read-only"
        copy="Read routed evidence, risk levels, verification confidence, and rubric outcomes. Final decisions stay with the supervisor."
        aside={
          <p className="font-[family-name:var(--font-mono)] text-[0.75rem] uppercase tracking-[0.12em] text-[var(--text-2)]">
            {props.reviewQueue.length} routed
          </p>
        }
      />
      {/* Same shape as the supervisor screen: pick a case from the table, read
          its evidence full width beneath. */}
      <div className="mb-5">
        <ReviewQueueList
          items={props.reviewQueue}
          isLoading={props.isLoadingQueue}
          onRefresh={props.onRefreshQueue}
          onOpen={props.onOpenReview}
          openItemId={props.reviewDetail?.item.id ?? null}
        />
      </div>
      <div className="grid gap-5 lg:grid-cols-12">
        <div className="lg:col-span-12">
          {(props.thesisKnowledgeGraph || props.isLoadingThesisKnowledgeGraph) && (
            <div className="mb-4">
              <ThesisKnowledgeGraphPanel graph={props.thesisKnowledgeGraph} isLoading={props.isLoadingThesisKnowledgeGraph} onClose={props.onCloseThesisKnowledgeGraph} />
            </div>
          )}
          <ReviewDetailPanel
            canDecide={false}
            reviewDetail={props.reviewDetail}
            decisionForm={initialDecisionForm}
            setDecisionForm={() => undefined}
            isSubmittingDecision={false}
            onSubmitDecision={() => undefined}
          />
        </div>
      </div>
    </>
  )
}
