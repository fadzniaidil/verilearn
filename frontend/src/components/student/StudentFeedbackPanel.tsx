import type { StudentFeedbackDetail } from '../../api/feedback'

export function StudentFeedbackPanel({
  feedback,
  isLoadingFeedback,
  onLoadFeedback,
}: {
  feedback: StudentFeedbackDetail[]
  isLoadingFeedback: boolean
  onLoadFeedback: () => void
}) {
  return (
    <div className="card mt-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">Feedback</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadFeedback}
          disabled={isLoadingFeedback}
        >
          {isLoadingFeedback ? 'Loading...' : 'Load'}
        </button>
      </div>
      <div className="card-body pt-2">
        {feedback.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            Feedback will appear after your supervisor reviews a routed submission.
          </p>
        ) : (
          feedback.map((item) => (
            <div className="feedback-item" key={item.id}>
              <span className="badge bg-gradient-info">{item.decision_status}</span>
              <p className="text-sm mt-2 mb-1">{item.summary}</p>
              <p className="text-xs text-secondary mb-0">
                {item.revision_suggestions.join(' ')}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
