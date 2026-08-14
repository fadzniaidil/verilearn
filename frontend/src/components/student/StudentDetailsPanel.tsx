import type { ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../../api/submissions'
import type { AssignedSupervisor } from '../../api/students'
import { formatBytes } from '../../lib/format'
import { RiskBadge } from '../RiskBadge'

type DetailTab = 'metadata' | 'versions' | 'analysis' | 'supervisor'

export function StudentDetailsPanel({
  activeTab,
  onChangeTab,
  submission,
  latestAnalysis,
  scoringResult,
  assignedSupervisors,
  onOpenMarkdown,
  onConvertMarkdown,
}: {
  activeTab: DetailTab
  onChangeTab: (tab: DetailTab) => void
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  assignedSupervisors: AssignedSupervisor[]
  onOpenMarkdown: (versionId: string) => void
  onConvertMarkdown: (versionId: string) => void
}) {
  const tabs: DetailTab[] = ['metadata', 'versions', 'analysis', 'supervisor']

  return (
    <div className="card student-details-card">
      <div className="card-header card-heading d-flex flex-wrap align-items-center justify-content-between gap-3">
        <div>
          <p className="text-uppercase text-xs font-weight-bold text-secondary mb-1">
            Details
          </p>
          <h2 className="h5 mb-0">Evidence and version history</h2>
        </div>
        <div className="detail-tabs" role="tablist" aria-label="Student details">
          {tabs.map((tab) => (
            <button
              className={`detail-tab ${activeTab === tab ? 'detail-tab-active' : ''}`}
              key={tab}
              type="button"
              role="tab"
              aria-selected={activeTab === tab}
              onClick={() => onChangeTab(tab)}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>
      <div className="card-body pt-2">
        {!submission ? (
          <p className="text-sm text-secondary mb-0">
            Submission details will appear after a thesis record is created.
          </p>
        ) : (
          <>
            {activeTab === 'metadata' && (
              <div className="row g-3">
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Title</p>
                    <p className="text-sm font-weight-bold mb-0">{submission.title}</p>
                  </div>
                </div>
                <div className="col-md-3">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Programme</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.programme || 'Not provided'}
                    </p>
                  </div>
                </div>
                <div className="col-md-3">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Status</p>
                    <p className="text-sm font-weight-bold mb-0">{submission.status}</p>
                  </div>
                </div>
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Student</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.student_name}
                    </p>
                    <p className="text-xs text-secondary mb-0">
                      {submission.student_email}
                    </p>
                  </div>
                </div>
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Named supervisor</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.supervisor_name || 'Not provided'}
                    </p>
                    <p className="text-xs text-secondary mb-0">
                      {submission.supervisor_email || 'No email recorded'}
                    </p>
                  </div>
                </div>
              </div>
            )}
            {activeTab === 'versions' && (
              <>
                {submission.versions.length === 0 ? (
                  <p className="text-sm text-secondary mb-0">
                    No versions uploaded yet. Upload the latest thesis draft to continue.
                  </p>
                ) : (
                  submission.versions.map((version) => (
                    <div className="version-row" key={version.id}>
                      <div>
                        <p className="text-sm font-weight-bold mb-1">
                          Version {version.version_number}
                        </p>
                        <p className="text-xs text-secondary mb-1">
                          {version.original_filename} · {formatBytes(version.file_size_bytes)}
                        </p>
                        <span
                          className={`badge ${
                            version.markdown_status === 'converted'
                              ? 'bg-gradient-success'
                              : version.markdown_status === 'failed'
                                ? 'bg-gradient-danger'
                                : 'bg-gradient-secondary'
                          }`}
                        >
                          Markdown {version.markdown_status}
                        </span>
                        {version.markdown_engine && (
                          <span className="badge bg-gradient-secondary ms-2">
                            {version.markdown_engine}
                          </span>
                        )}
                        {version.markdown_error && (
                          <p className="text-xs text-danger mt-2 mb-0">
                            {version.markdown_error}
                          </p>
                        )}
                      </div>
                      {version.markdown_status === 'converted' ? (
                        <button
                          className="btn btn-outline-dark btn-sm mb-0"
                          type="button"
                          onClick={() => onOpenMarkdown(version.id)}
                        >
                          Review MD
                        </button>
                      ) : (
                        <button
                          className="btn btn-outline-primary btn-sm mb-0"
                          type="button"
                          onClick={() => onConvertMarkdown(version.id)}
                        >
                          Generate MD
                        </button>
                      )}
                    </div>
                  ))
                )}
              </>
            )}
            {activeTab === 'analysis' && (
              <>
                {!latestAnalysis ? (
                  <p className="text-sm text-secondary mb-0">
                    Run analysis after uploading a version to see citation and reference evidence.
                  </p>
                ) : (
                  <>
                    <div className="row text-center g-3">
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.citation_count}</h4>
                          <p className="text-xs text-secondary mb-0">Citations</p>
                        </div>
                      </div>
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.reference_count}</h4>
                          <p className="text-xs text-secondary mb-0">References</p>
                        </div>
                      </div>
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.paragraph_count}</h4>
                          <p className="text-xs text-secondary mb-0">Paragraphs</p>
                        </div>
                      </div>
                    </div>
                    {latestAnalysis.uncertainty_flags.length > 0 && (
                      <div className="mt-3 d-flex flex-wrap gap-2">
                        {latestAnalysis.uncertainty_flags.map((flag) => (
                          <span className="badge bg-gradient-warning" key={flag}>
                            {flag.replaceAll('_', ' ')}
                          </span>
                        ))}
                      </div>
                    )}
                  </>
                )}
                {scoringResult && (
                  <div className="analysis-routing mt-4">
                    <div>
                      <p className="text-sm text-secondary mb-0">Rubric score</p>
                      <h4 className="h3 mb-0">{scoringResult.rubric_score.total_score}/20</h4>
                    </div>
                    <div>
                      <RiskBadge level={scoringResult.risk_assessment.risk_level} />
                      <p className="text-sm text-secondary mt-2 mb-0">
                        {scoringResult.risk_assessment.explanation}
                      </p>
                    </div>
                  </div>
                )}
              </>
            )}
            {activeTab === 'supervisor' && (
              <>
                {assignedSupervisors.length === 0 ? (
                  <p className="text-sm text-secondary mb-0">
                    No active supervisor assignment loaded yet. A supervisor assignment is
                    required before submission.
                  </p>
                ) : (
                  assignedSupervisors.map((supervisor) => (
                    <div className="assigned-supervisor" key={supervisor.assignment_id}>
                      <div>
                        <p className="text-sm font-weight-bold mb-1">
                          {supervisor.supervisor_name}
                        </p>
                        <p className="text-xs text-secondary mb-0">
                          {supervisor.supervisor_email} · @{supervisor.supervisor_username}
                        </p>
                      </div>
                      <span className="badge bg-gradient-success">active</span>
                    </div>
                  ))
                )}
              </>
            )}
          </>
        )}
      </div>
    </div>
  )
}
