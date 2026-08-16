import type { FormEvent } from 'react'

import type { ClaimAnalysisRun, ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../../api/submissions'
import { formatBytes } from '../../lib/format'
import type { FormState } from '../../types'

export function CurrentSubmissionCard(props: {
  form: FormState
  setForm: (form: FormState) => void
  submission: SubmissionDetail | null
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  latestAnalysis: ParsedDocumentDetail | null
  claimAnalysis: ClaimAnalysisRun | null
  scoringResult: ScoringResult | null
  isCreating: boolean
  isUploading: boolean
  isAnalyzing: boolean
  isVerifying: boolean
  isScoring: boolean
  canUpload: boolean
  canAnalyze: boolean
  canVerify: boolean
  canScore: boolean
  onCreateSubmission: (event: FormEvent<HTMLFormElement>) => void
  onUpload: () => void
  onAnalyze: () => void
  onRefreshAnalysis: () => void
  onVerifyReferences: () => void
  onAnalyzeClaims: () => void
  onScoreAndRoute: () => void
}) {
  const {
    form,
    setForm,
    submission,
    selectedFile,
    setSelectedFile,
    latestAnalysis,
    claimAnalysis,
    scoringResult,
  } = props
  const latestVersion = submission?.versions.at(-1) ?? null
  const actionTitle = !submission
    ? 'Create your submission'
    : !latestVersion
      ? 'Upload the first thesis version'
      : !latestAnalysis
        ? 'Run the thesis analysis'
        : !scoringResult
          ? 'Verify references and route'
          : 'Check supervisor feedback'
  const actionCopy = !submission
    ? 'Start by entering the thesis details. A supervisor assignment is required before the backend accepts the submission.'
    : !latestVersion
      ? 'Attach the latest thesis draft so this submission has an auditable version record.'
      : !latestAnalysis
        ? 'Parse the uploaded thesis to extract citations, references, and review evidence.'
        : !scoringResult
          ? 'Run reference verification first, then score and route the submission for review where needed.'
          : 'Automated checks are recorded. Feedback appears after supervisor review when the submission is routed.'

  return (
    <div className="card student-action-card">
      <div className="card-header card-heading d-flex align-items-start justify-content-between gap-3">
        <div>
          <p className="text-uppercase text-xs font-weight-bold text-secondary mb-1">
            Current submission
          </p>
          <h2 className="h5 mb-0">{actionTitle}</h2>
        </div>
        {submission && <span className="badge bg-gradient-info">{submission.status}</span>}
      </div>
      <div className="card-body pt-2">
        <p className="text-sm text-secondary">{actionCopy}</p>
        {!submission ? (
          <form onSubmit={props.onCreateSubmission}>
            <div className="row g-3">
              <div className="col-12">
                <label className="form-label" htmlFor="submission-title">
                  Thesis title
                </label>
                <input
                  id="submission-title"
                  required
                  className="form-control"
                  value={form.title}
                  onChange={(event) => setForm({ ...form, title: event.target.value })}
                />
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="submission-student-name">
                  Student name
                </label>
                <input
                  id="submission-student-name"
                  required
                  className="form-control"
                  value={form.student_name}
                  onChange={(event) => setForm({ ...form, student_name: event.target.value })}
                />
              </div>
              <div className="col-md-6">
                <label className="form-label" htmlFor="submission-student-email">
                  Student email
                </label>
                <input
                  id="submission-student-email"
                  required
                  type="email"
                  className="form-control"
                  value={form.student_email}
                  onChange={(event) => setForm({ ...form, student_email: event.target.value })}
                />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="submission-programme">
                  Programme
                </label>
                <input
                  id="submission-programme"
                  className="form-control"
                  value={form.programme}
                  onChange={(event) => setForm({ ...form, programme: event.target.value })}
                />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="submission-supervisor-name">
                  Supervisor name
                </label>
                <input
                  id="submission-supervisor-name"
                  className="form-control"
                  value={form.supervisor_name}
                  onChange={(event) => setForm({ ...form, supervisor_name: event.target.value })}
                />
              </div>
              <div className="col-md-4">
                <label className="form-label" htmlFor="submission-supervisor-email">
                  Supervisor email
                </label>
                <input
                  id="submission-supervisor-email"
                  type="email"
                  className="form-control"
                  value={form.supervisor_email}
                  onChange={(event) =>
                    setForm({ ...form, supervisor_email: event.target.value })
                  }
                />
              </div>
            </div>
            <button className="btn bg-gradient-dark mt-4 mb-0" disabled={props.isCreating}>
              {props.isCreating ? 'Creating...' : 'Create submission'}
            </button>
          </form>
        ) : (
          <>
            <div className="upload-zone">
              <label className="form-label" htmlFor="thesis-file-input">
                Thesis draft file
              </label>
              <input
                id="thesis-file-input"
                type="file"
                accept=".docx,.pdf,.txt,.md"
                className="form-control"
                disabled={props.isUploading}
                onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
              />
              {selectedFile ? (
                <p className="text-sm text-secondary mt-2 mb-0">
                  {selectedFile.name} ({formatBytes(selectedFile.size)})
                </p>
              ) : (
                <p className="text-xs text-secondary mt-2 mb-0">
                  Accepted formats: DOCX, PDF, TXT, or Markdown. Maximum size: 50 MB.
                </p>
              )}
            </div>
            <div className="d-flex flex-wrap gap-2">
              {!latestVersion && (
                <button
                  className="btn bg-gradient-dark mb-0"
                  type="button"
                  disabled={!props.canUpload}
                  onClick={props.onUpload}
                >
                  {props.isUploading ? 'Uploading...' : 'Upload version'}
                </button>
              )}
              {latestVersion && !latestAnalysis && (
                <button
                  className="btn bg-gradient-dark mb-0"
                  type="button"
                  disabled={!props.canAnalyze}
                  onClick={props.onAnalyze}
                >
                  {props.isAnalyzing ? 'Analyzing...' : 'Run analysis'}
                </button>
              )}
              {latestAnalysis && !scoringResult && (
                <button
                  className="btn btn-outline-dark mb-0"
                  type="button"
                  disabled={!latestAnalysis}
                  onClick={props.onAnalyzeClaims}
                >
                  {claimAnalysis ? 'Re-run claim analysis' : 'Analyze claims'}
                </button>
              )}
              {latestAnalysis && !scoringResult && (
                <button
                  className="btn bg-gradient-dark mb-0"
                  type="button"
                  disabled={!props.canVerify}
                  onClick={props.onVerifyReferences}
                >
                  {props.isVerifying ? 'Verifying...' : 'Verify references'}
                </button>
              )}
              {latestAnalysis && !scoringResult && (
                <button
                  className="btn btn-outline-dark mb-0"
                  type="button"
                  disabled={!props.canScore}
                  onClick={props.onScoreAndRoute}
                >
                  {props.isScoring ? 'Scoring...' : 'Score and route'}
                </button>
              )}
              {latestVersion && (
                <button
                  className="btn btn-outline-dark mb-0"
                  type="button"
                  disabled={!props.canUpload}
                  onClick={props.onUpload}
                >
                  {props.isUploading ? 'Uploading...' : 'Upload new version'}
                </button>
              )}
              {latestVersion && (
                <button
                  className="btn btn-outline-dark mb-0"
                  type="button"
                  disabled={!submission}
                  onClick={props.onRefreshAnalysis}
                >
                  Refresh analysis
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
