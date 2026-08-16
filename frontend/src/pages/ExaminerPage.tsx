import type { ReviewQueueDetail, ReviewQueueSummary } from '../api/review'
import { PageIntro } from '../components/PageIntro'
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
      <PageIntro
        eyebrow="Examiner workspace"
        title="Inspect evidence read-only"
        copy="Review routed evidence, risk levels, verification confidence, and rubric outcomes without recording final decisions."
      />
      <div className="row g-4">
        <div className="col-lg-4">
          <ReviewQueueList
            items={props.reviewQueue}
            isLoading={props.isLoadingQueue}
            onRefresh={props.onRefreshQueue}
            onOpen={props.onOpenReview}
          />
        </div>
        <div className="col-lg-8">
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
