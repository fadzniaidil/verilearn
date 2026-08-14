import type { ReferenceVerificationDetail } from '../api/submissions'

export function VerificationEvidenceSummary({
  verification,
}: {
  verification: ReferenceVerificationDetail
}) {
  const evidence = verification.evidence_json ?? {}
  const matchFeatures = evidence.match_features ?? {}
  const source = evidence.source ?? verification.source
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
          {verification.status} · {Math.round(verification.confidence * 100)}%
        </span>
        <span className="evidence-chip">Source: {source}</span>
        <span className="evidence-chip">Lookup: {evidence.lookup_type ?? 'unknown'}</span>
      </div>
      <div className="d-flex flex-wrap gap-2 mt-2">
        <span className={`evidence-chip ${matchFeatures.doi_match ? 'evidence-chip-ok' : ''}`}>
          DOI {matchFeatures.doi_match ? 'match' : 'not matched'}
        </span>
        {titleSimilarity !== null && (
          <span className="evidence-chip">Title {titleSimilarity}%</span>
        )}
        {authorOverlap !== null && (
          <span className="evidence-chip">Author {authorOverlap}%</span>
        )}
        <span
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
        </span>
      </div>
      <p className="text-xs text-secondary mt-2 mb-0">{verification.match_explanation}</p>
    </div>
  )
}
