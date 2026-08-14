import type { SubmissionDetail } from '../../api/submissions'

export function StudentSubmissionList({
  submission,
  studentSubmissions,
  isLoadingStudentSubmissions,
  onLoadStudentSubmissions,
  onSelectSubmission,
}: {
  submission: SubmissionDetail | null
  studentSubmissions: SubmissionDetail[]
  isLoadingStudentSubmissions: boolean
  onLoadStudentSubmissions: () => void
  onSelectSubmission: (submission: SubmissionDetail) => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">My Submissions</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadStudentSubmissions}
          disabled={isLoadingStudentSubmissions}
        >
          {isLoadingStudentSubmissions ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body pt-2">
        {studentSubmissions.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No submissions yet. Create your first thesis submission to begin verification.
          </p>
        ) : (
          studentSubmissions.map((item) => (
            <button
              className={`submission-list-item submission-list-item-compact ${
                submission?.id === item.id ? 'submission-list-item-active' : ''
              }`}
              key={item.id}
              type="button"
              onClick={() => onSelectSubmission(item)}
            >
              <span>
                <strong>{item.title}</strong>
                <small>
                  {item.versions.length} version{item.versions.length === 1 ? '' : 's'}
                </small>
              </span>
              <span className="badge bg-gradient-info">{item.status}</span>
            </button>
          ))
        )}
      </div>
    </div>
  )
}
