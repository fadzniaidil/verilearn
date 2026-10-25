import { useEffect, useState } from 'react'

import { fetchVaultStatus, type VaultStatus } from '../../api/researchLibrary'
import { EmptyState } from '../EmptyState'

/**
 * Read-only status for the Second Brain vault.
 *
 * Grounding fails quietly when the vault is not attached — no excerpts looks
 * exactly like no supporting evidence — so this exists to make the connection
 * visible. It also reports how many notes a human has actually reviewed, because
 * an AI-generated note used to ground an AI hallucination check is weaker
 * evidence than it appears.
 */
export function SecondBrainVaultPanel() {
  const [status, setStatus] = useState<VaultStatus | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void fetchVaultStatus()
      .then(setStatus)
      .catch((reason: unknown) =>
        setError(reason instanceof Error ? reason.message : 'Could not read vault status'),
      )
  }, [])

  if (error) return <p className="text-sm text-danger mb-0">{error}</p>
  if (!status) return <p className="text-sm text-secondary mb-0">Reading vault…</p>

  if (!status.attached) {
    return (
      <EmptyState
        title="No vault attached"
        copy="SECOND_BRAIN_VAULT_DIR is unset or does not point at a readable directory. Claim and reference checks will run without grounding evidence and report themselves unverified rather than clean."
      />
    )
  }

  const unreviewed = status.paper_count - status.human_reviewed

  return (
    <>
      <p className="text-xs text-secondary">
        Reading <code>{status.root}</code>
      </p>
      <div className="row g-3 mt-1">
        {[
          { label: 'Paper notes', value: status.paper_count },
          { label: 'With full source text', value: status.papers_with_source_text },
          { label: 'With DOI', value: status.papers_with_doi },
          { label: 'Human reviewed', value: status.human_reviewed },
        ].map((tile) => (
          <div className="col-md-3 col-6" key={tile.label}>
            <div className="metric-box compact-metric">
              <p className="text-xs text-secondary mb-1">{tile.label}</p>
              <strong>{tile.value}</strong>
            </div>
          </div>
        ))}
      </div>
      {unreviewed > 0 && (
        <div className="alert alert-warning mt-3 mb-0">
          {unreviewed} of {status.paper_count} notes are AI-generated and unreviewed. Evidence
          drawn from them carries that status through to the supervisor, but treat grounded
          conclusions as provisional until the vault is audited.
        </div>
      )}
      <p className="text-xs text-secondary mt-3 mb-0">
        Read-only. Ingestion, synthesis, and auditing are performed by the vault&rsquo;s own
        tooling and the Claude Code CLI that drives it.
      </p>
    </>
  )
}
