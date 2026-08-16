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
              <div className="d-flex flex-wrap align-items-center justify-content-between gap-2">
                <span className="badge bg-gradient-info">
                  {item.decision_status.replaceAll('_', ' ')}
                </span>
                <time className="text-xs text-secondary" dateTime={item.created_at}>
                  {new Date(item.created_at).toLocaleDateString()}
                </time>
              </div>
              <p className="text-sm mt-2 mb-1">{item.summary}</p>
              <h3 className="h6 mt-3 mb-2">Issues and evidence</h3>
              <div className="d-grid gap-2">
                {item.issues.map((issue, index) => (
                  <div className="metric-box" key={`${issue.reference_id ?? 'overall'}-${index}`}>
                    <p className="text-sm font-weight-bold mb-1">{issue.citation_or_reference}</p>
                    <p className="text-sm mb-1">{issue.issue}</p>
                    <p className="text-xs text-secondary mb-0">Evidence: {issue.evidence}</p>
                  </div>
                ))}
              </div>
              <h3 className="h6 mt-3 mb-2">Revision suggestions</h3>
              <ul className="text-sm text-secondary mb-0 ps-3">
                {item.revision_suggestions.map((suggestion, index) => (
                  <li className="mb-1" key={`${item.id}-suggestion-${index}`}>
                    {suggestion}
                  </li>
                ))}
              </ul>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
