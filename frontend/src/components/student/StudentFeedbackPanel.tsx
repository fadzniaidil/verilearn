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
    <section className="student-feedback" aria-labelledby="student-feedback-heading">
      <header className="student-panel-header">
        <div>
          <h2 id="student-feedback-heading">Supervisor feedback</h2>
          <p>Use these notes to plan your next version.</p>
        </div>
        <button type="button" onClick={onLoadFeedback} disabled={isLoadingFeedback}>
          {isLoadingFeedback ? 'Refreshing…' : 'Refresh feedback'}
        </button>
      </header>
      {feedback.length === 0 ? (
        <div className="student-feedback-empty">
          <span aria-hidden="true">✳</span>
          <div>
            <strong>No feedback yet</strong>
            <p>Comments will appear here after your supervisor reviews a flagged draft.</p>
          </div>
        </div>
      ) : (
        <div className="student-feedback-list">
          {feedback.map((item) => (
            <article className="student-feedback-entry" key={item.id}>
              <div className="student-feedback-meta">
                <span className="student-feedback-decision">{item.decision_status.replaceAll('_', ' ')}</span>
                <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleDateString()}</time>
              </div>
              <p className="student-feedback-summary">{item.summary}</p>
              {item.issues.length > 0 && (
                <div className="student-feedback-section">
                  <h3>Issues and evidence</h3>
                  <ul className="student-feedback-issues">
                    {item.issues.map((issue, index) => (
                      <li key={`${issue.reference_id ?? 'overall'}-${index}`}>
                        <strong>{issue.citation_or_reference}</strong>
                        <p>{issue.issue}</p>
                        <small>Evidence: {issue.evidence}</small>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {item.revision_suggestions.length > 0 && (
                <div className="student-feedback-section">
                  <h3>For your next draft</h3>
                  <ul className="student-feedback-suggestions">
                    {item.revision_suggestions.map((suggestion, index) => (
                      <li key={`${item.id}-suggestion-${index}`}>{suggestion}</li>
                    ))}
                  </ul>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
