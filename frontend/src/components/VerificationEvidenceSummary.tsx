import type { ReferenceVerificationDetail } from '../api/submissions'

const statusCopy: Record<string, { label: string; guidance: string }> = {
  verified: {
    label: 'Metadata matched',
    guidance: 'The source record strongly matches the reference in this draft.',
  },
  uncertain: {
    label: 'Possible match',
    guidance: 'A record was found, but the details need a person to compare them.',
  },
  not_found: {
    label: 'No record found',
    guidance: 'This database did not find the work. That alone does not mean the source is fabricated.',
  },
  lookup_failed: {
    label: 'Lookup unavailable',
    guidance: 'The source could not be checked during this run. Review the reference manually or retry later.',
  },
  conflict: {
    label: 'Metadata conflict',
    guidance: 'The returned record disagrees with details in the draft and needs human review.',
  },
}

export function VerificationEvidenceSummary({
  verification,
}: {
  verification: ReferenceVerificationDetail
}) {
  const evidence = verification.evidence_json ?? {}
  const matchFeatures = evidence.match_features ?? {}
  const source = evidence.source ?? verification.source
  const status = statusCopy[verification.status] ?? {
    label: verification.status.replaceAll('_', ' '),
    guidance: 'Review the recorded evidence before making a decision.',
  }
  const titleSimilarity =
    typeof matchFeatures.title_similarity === 'number'
      ? Math.round(matchFeatures.title_similarity * 100)
      : null
  const authorOverlap =
    typeof matchFeatures.author_overlap === 'number'
      ? Math.round(matchFeatures.author_overlap * 100)
      : null

  return (
    <div className="verification-evidence">
      <div className="d-flex flex-wrap align-items-center gap-2">
        <span className="badge bg-gradient-secondary">
          {status.label} · {Math.round(verification.confidence * 100)}% match confidence
        </span>
        <span className="evidence-chip">Source: {source}</span>
        <span className="evidence-chip">Lookup: {evidence.lookup_type ?? 'unknown'}</span>
      </div>
      <p className="text-sm text-secondary mt-2 mb-0">{status.guidance}</p>
      <div className="d-flex flex-wrap gap-2 mt-2">
        {evidence.matched_metadata?.doi && (
          <span className={`evidence-chip ${matchFeatures.doi_match ? 'evidence-chip-ok' : ''}`}>
            DOI {matchFeatures.doi_match ? 'matches' : 'needs comparison'}
          </span>
        )}
        {titleSimilarity !== null && (
          <span className="evidence-chip">Title {titleSimilarity}%</span>
        )}
        {authorOverlap !== null && (
          <span className="evidence-chip">Author {authorOverlap}%</span>
        )}
        {(evidence.matched_metadata?.publication_year || matchFeatures.publication_year_conflict) && <span
          className={`evidence-chip ${
            matchFeatures.publication_year_match ? 'evidence-chip-ok' : ''
          } ${matchFeatures.publication_year_conflict ? 'evidence-chip-risk' : ''}`}
        >
          Year{' '}
          {matchFeatures.publication_year_conflict
            ? 'conflict'
            : matchFeatures.publication_year_match
              ? 'match'
              : 'not matched'}
        </span>}
      </div>
      <p className="text-xs text-secondary mt-2 mb-0">{verification.match_explanation}</p>
    </div>
  )
}
