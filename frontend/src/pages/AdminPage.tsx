import type { FormEvent } from 'react'

import type { AuthSession } from '../api/auth'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { formatPermission } from '../lib/format'
import type { AssignmentFormState } from '../types'
import type { ResearchLibraryCandidate, ResearchLibraryPaper } from '../api/admin'
import { AISettingsPanel } from '../components/admin/AISettingsPanel'

export function AdminPage({
  session,
  assignmentForm,
  setAssignmentForm,
  isAssigningSupervisor,
  onAssignStudentSupervisor,
  researchLibraryCandidates,
  researchLibraryPapers,
  isLoadingResearchLibrary,
  ingestingCrawlerPaperId,
  onLoadResearchLibrary,
  onIngestCrawlerPaper,
  onIngestPaperContent,
  onOpenPaperMarkdown,
}: {
  session: AuthSession
  assignmentForm: AssignmentFormState
  setAssignmentForm: (form: AssignmentFormState) => void
  isAssigningSupervisor: boolean
  onAssignStudentSupervisor: (event: FormEvent<HTMLFormElement>) => void
  researchLibraryCandidates: ResearchLibraryCandidate[]
  researchLibraryPapers: ResearchLibraryPaper[]
  isLoadingResearchLibrary: boolean
  ingestingCrawlerPaperId: string | null
  onLoadResearchLibrary: () => void
  onIngestCrawlerPaper: (crawlerPaperId: string) => void
  onIngestPaperContent: (paperId: string) => void
  onOpenPaperMarkdown: (paperId: string, artifactId: string) => void
}) {
  const matrix = [
    ['Student', 'Submission upload, analysis run, feedback view'],
    ['Supervisor', 'Queue review, expert decisions, supervisor dashboard'],
    ['Admin', 'Role and permission governance, settings, audit views'],
    ['Examiner', 'Read-only evidence inspection and rubric review'],
    ['Programme Coordinator', 'Programme reports and workload visibility'],
  ]

  return (
    <>
      <PageHeader
        eyebrow="Admin workspace"
        title="Govern access and auditability"
        copy="Manage role boundaries, assign students to supervisors, and keep supervision accountable before submissions begin."
      />
      <div className="mb-6 grid gap-5 lg:grid-cols-12">
        {/* Assigning a supervisor is the gate on the whole cycle — a student
            cannot submit until this link exists — so it leads the screen. */}
        <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)] lg:col-span-5">
          <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
            Assign a supervisor
          </h2>
          <p className="mt-1 mb-4 text-[0.875rem] text-[var(--text-2)]">
            A student cannot create a submission until they are linked to a
            supervisor. Use the usernames people sign in with.
          </p>
          <form onSubmit={onAssignStudentSupervisor}>
            <label className="form-label" htmlFor="assign-student-username">
              Student username
            </label>
            <input
              id="assign-student-username"
              className="form-control mb-3"
              value={assignmentForm.student_username}
              onChange={(event) =>
                setAssignmentForm({ ...assignmentForm, student_username: event.target.value })
              }
            />
            <label className="form-label" htmlFor="assign-supervisor-username">
              Supervisor username
            </label>
            <input
              id="assign-supervisor-username"
              className="form-control mb-4"
              value={assignmentForm.supervisor_username}
              onChange={(event) =>
                setAssignmentForm({ ...assignmentForm, supervisor_username: event.target.value })
              }
            />
            <button className="btn bg-gradient-primary mb-0 w-100" disabled={isAssigningSupervisor}>
              {isAssigningSupervisor ? 'Assigning...' : 'Assign student'}
            </button>
          </form>
        </section>

        <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)] lg:col-span-7">
          <h2 className="mb-4 font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
            What each role can reach
          </h2>
          <dl className="divide-y divide-[var(--line)] border-t border-[var(--line)]">
            {matrix.map(([role, access]) => (
              <div key={role} className="grid gap-1 py-3 sm:grid-cols-[10rem_1fr] sm:gap-4">
                <dt className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                  {role}
                </dt>
                <dd className="text-[0.875rem] text-[var(--text-2)]">{access}</dd>
              </div>
            ))}
          </dl>

          <details className="mt-5 border-t border-[var(--line)] pt-4">
            <summary className="cursor-pointer text-[0.875rem] font-semibold text-[var(--text)]">
              Your own session ({session.user.email})
            </summary>
            <ul className="mt-3 flex flex-wrap gap-2">
              {session.permissions.map((permission) => (
                <li
                  key={permission}
                  className="rounded-[var(--r-pill)] bg-[var(--signal-bg)] px-3 py-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.08em] text-[var(--signal)]"
                >
                  {formatPermission(permission)}
                </li>
              ))}
            </ul>
          </details>
        </section>
      </div>

      <div className="mb-6">
        <AISettingsPanel />
      </div>

      <div className="card mt-4">
        <div className="card-header card-heading d-flex justify-content-between align-items-center">
          <div>
            <h2 className="h5 mb-1">Second-brain Research Library</h2>
            <p className="text-sm text-secondary mb-0">Promote stored crawler records into the curated shared library. Thesis links use exact DOI only.</p>
          </div>
          <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={onLoadResearchLibrary} disabled={isLoadingResearchLibrary}>
            {isLoadingResearchLibrary ? 'Loading…' : 'Refresh'}
          </button>
        </div>
        <div className="card-body">
          <p className="text-xs text-secondary">Library papers: {researchLibraryPapers.length}. Source PDFs and extracted Markdown are stored under this project's second-brain storage.</p>
          {researchLibraryPapers.length > 0 && (
            <div className="table-responsive mb-4">
              <table className="table align-items-center mb-0">
                <thead><tr><th>Library paper</th><th>Content</th><th>Review</th><th /></tr></thead>
                <tbody>
                  {researchLibraryPapers.map((paper) => (
                    <tr key={paper.id}>
                      <td><p className="text-sm font-weight-bold mb-0">{paper.title}</p><span className="text-xs text-secondary">{paper.normalized_doi ?? 'No DOI'}</span></td>
                      <td><span className={`badge ${paper.latest_content?.extraction_status === 'completed' ? 'bg-success' : 'bg-warning'}`}>{paper.latest_content?.extraction_status ?? 'metadata only'}</span>{paper.latest_content?.extraction_error && <p className="text-xs text-danger mt-1 mb-0">{paper.latest_content.extraction_error}</p>}</td>
                      <td><span className="badge bg-gradient-secondary">{paper.review_status}</span></td>
                      <td className="d-flex flex-wrap gap-2">
                        <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={() => onIngestPaperContent(paper.id)}>Ingest content</button>
                        {paper.latest_content?.extraction_status === 'completed' && <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={() => onOpenPaperMarkdown(paper.id, paper.latest_content!.id)}>Open Markdown</button>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {researchLibraryCandidates.length === 0 ? (
            <EmptyState
              title="No crawler results stored"
              copy="Download an open-access result from the crawler first. Stored records appear here ready to promote into the shared library."
            />
          ) : (
            <div className="table-responsive">
              <table className="table align-items-center mb-0">
                <thead><tr><th>Paper</th><th>Source</th><th>DOI</th><th>Status</th><th /></tr></thead>
                <tbody>
                  {researchLibraryCandidates.map((paper) => (
                    <tr key={paper.id}>
                      <td><p className="text-sm font-weight-bold mb-0">{paper.title}</p><span className="text-xs text-secondary">{paper.publication_year ?? 'Year unknown'}</span></td>
                      <td className="text-sm">{paper.source_db}</td>
                      <td className="text-xs">{paper.doi ?? 'No DOI—review required'}</td>
                      <td><span className={`badge ${paper.already_ingested ? 'bg-success' : 'bg-gradient-secondary'}`}>{paper.already_ingested ? 'ingested' : 'candidate'}</span></td>
                      <td>
                        <button className="btn btn-outline-dark btn-sm mb-0" type="button" disabled={paper.already_ingested || ingestingCrawlerPaperId === paper.id} onClick={() => onIngestCrawlerPaper(paper.id)}>
                          {ingestingCrawlerPaperId === paper.id ? 'Ingesting…' : 'Ingest'}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
