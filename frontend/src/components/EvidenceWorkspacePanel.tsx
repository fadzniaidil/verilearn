import { useMemo, useState } from 'react'

import type { EvidenceWorkspace } from '../api/supervisors'
import { StatTile } from './StatTile'

export function EvidenceWorkspacePanel(props: {
  workspace: EvidenceWorkspace | null
  isLoading: boolean
  onClose: () => void
}) {
  const [showAllClaims, setShowAllClaims] = useState(false)
  const [query, setQuery] = useState('')
  const claims = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return (props.workspace?.claims ?? []).filter(
      (claim) =>
        (showAllClaims || claim.requires_human_review) &&
        (!needle ||
          claim.claim_text.toLowerCase().includes(needle) ||
          claim.citation_text?.toLowerCase().includes(needle)),
    )
  }, [props.workspace, query, showAllClaims])

  if (props.isLoading) {
    return <div className="card"><div className="card-body p-4">Loading evidence workspace…</div></div>
  }
  if (!props.workspace) return null

  const workspace = props.workspace
  const referencesById = new Map(workspace.references.map((reference) => [reference.id, reference]))
  const omittedPages = workspace.parser_uncertainty_flags.find((flag) => flag.startsWith('pdf_text_layer_omitted_leading_pages:'))?.split(':')[1]
  const unreadablePages = workspace.parser_uncertainty_flags.find((flag) => flag.startsWith('pdf_text_layer_missing_pages:'))?.split(':')[1]
  return (
    <section className="card" aria-labelledby="evidence-workspace-heading">
      <div className="card-header card-heading d-flex justify-content-between align-items-start gap-3">
        <div>
          <p className="text-xs text-uppercase text-secondary mb-1">Read-only evidence workspace</p>
          <h2 className="h5 mb-1" id="evidence-workspace-heading">{workspace.title}</h2>
          <p className="text-sm text-secondary mb-0">{workspace.student_name} · version-scoped analysis</p>
        </div>
        <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={props.onClose}>Close</button>
      </div>
      <div className="card-body">
        <div className="alert alert-info" role="note">
          Automated review evidence—not a final academic judgement. Uncertain and conflicting items require human review.
        </div>
        {workspace.parser_uncertainty_flags.includes('pdf_text_layer_only') && (
          <div className="alert alert-warning" role="note">
            This evidence was extracted from the PDF text layer. Images and layout may be missing.
            {omittedPages && ` ${omittedPages} leading originality-report pages were omitted.`}
            {unreadablePages && ` ${unreadablePages} selected pages had no readable text.`}
            {' '}Check the original PDF before deciding.
          </div>
        )}
        <div className="row g-3 mb-4">
          <div className="col-md-4"><StatTile label="Claims" value={String(workspace.claim_count)} /></div>
          <div className="col-md-4"><StatTile label="Require review" value={String(workspace.review_required_count)} /></div>
          <div className="col-md-4"><StatTile label="References" value={String(workspace.reference_count)} /></div>
        </div>
        {!workspace.claim_analysis_run_id ? (
          <p className="text-sm text-secondary mb-0">No claim analysis exists for the current thesis version yet.</p>
        ) : (
          <>
            <div className="d-flex flex-wrap gap-2 align-items-center mb-3">
              <input
                className="form-control"
                style={{ maxWidth: 360 }}
                aria-label="Search claims"
                placeholder="Search claim or citation text"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
              <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={() => setShowAllClaims((value) => !value)}>
                {showAllClaims ? 'Show review items' : 'Show all claims'}
              </button>
            </div>
            {claims.length === 0 ? (
              <p className="text-sm text-secondary">No claims match this view.</p>
            ) : (
              <div className="d-grid gap-3">
                {claims.map((claim) => {
                  const reference = claim.reference_id ? referencesById.get(claim.reference_id) : undefined
                  return (
                    <article className="metric-box" key={claim.id}>
                      <div className="d-flex flex-wrap gap-2 mb-2">
                        <span className="badge bg-gradient-secondary">{claim.claim_type}</span>
                        <span className={`badge ${claim.support_status === 'supported' ? 'bg-success' : 'bg-warning'}`}>{claim.support_status.replaceAll('_', ' ')}</span>
                        {claim.requires_human_review && <span className="badge bg-danger">human review</span>}
                      </div>
                      <p className="text-sm font-weight-bold mb-2">{claim.claim_text}</p>
                      <p className="text-xs text-secondary mb-2">Paragraph {claim.paragraph_index + 1} · alignment {Math.round(claim.alignment_score * 100)}% · argument strength {Math.round(claim.argument_strength * 100)}%</p>
                      <p className="text-sm mb-2">{claim.explanation}</p>
                      {claim.citation_text && <p className="text-xs mb-1"><strong>Citation:</strong> {claim.citation_text}</p>}
                      {reference && <p className="text-xs mb-0"><strong>Reference:</strong> {reference.title ?? reference.raw_text} · {reference.verification_status ?? 'not verified'}</p>}
                    </article>
                  )
                })}
              </div>
            )}
          </>
        )}
        <details className="mt-4" open={!workspace.claim_analysis_run_id}>
          <summary className="font-semibold">Extracted references ({workspace.reference_count})</summary>
          {workspace.references.length === 0 ? (
            <p className="text-sm text-secondary mt-3">No references were extracted from this version.</p>
          ) : (
            <div className="d-grid gap-2 mt-3">
              {workspace.references.map((reference) => (
                <article className="metric-box" key={reference.id}>
                  <p className="text-sm font-weight-bold mb-1">{reference.title ?? reference.raw_text}</p>
                  <p className="text-xs text-secondary mb-1">
                    Crossref: {reference.verification_status ?? 'not checked'}
                    {reference.plausibility_status && ` · AI plausibility: ${reference.plausibility_status}`}
                    {reference.doi && ` · DOI: ${reference.doi}`}
                  </p>
                  {reference.uncertainty_flags.length > 0 && (
                    <p className="text-xs text-secondary mb-0">Check manually: {reference.uncertainty_flags.join(', ')}</p>
                  )}
                </article>
              ))}
            </div>
          )}
        </details>
      </div>
    </section>
  )
}
