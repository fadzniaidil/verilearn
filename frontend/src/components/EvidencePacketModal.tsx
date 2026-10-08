import { useEffect, useState, type ReactNode } from 'react'

import { fetchEvidencePacket, type EvidencePacket } from '../api/evidencePacket'
import { Modal } from './Modal'

/**
 * The full record for one thesis version, laid out to be read and handed over.
 *
 * Academic judgements get appealed, and an appeal needs the evidence in a form a
 * person can read — not a database a developer has to query. Everything here is
 * a stored row: nothing is recomputed, so what it shows is what the decision was
 * actually made on.
 *
 * Absence is stated rather than hidden. A missing rubric score says so, because
 * "this was never scored" is itself part of the record an appeal may turn on.
 */
export function EvidencePacketModal({
  submissionId,
  onClose,
}: {
  submissionId: string
  onClose: () => void
}) {
  const [packet, setPacket] = useState<EvidencePacket | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    void (async () => {
      try {
        const loaded = await fetchEvidencePacket(submissionId)
        if (!cancelled) setPacket(loaded)
      } catch (caught) {
        if (!cancelled) {
          setError(caught instanceof Error ? caught.message : 'Could not load the record')
        }
      }
    })()
    return () => {
      cancelled = true
    }
  }, [submissionId])

  return (
    <Modal open title="Evidence record" onClose={onClose}>
      {error && (
        <p className="text-sm text-[var(--conflict)]" role="alert">
          {error}
        </p>
      )}
      {!packet && !error && <p className="text-sm text-[var(--text-2)]">Loading the record...</p>}
      {packet && (
        <article className="flex flex-col gap-5">
          <header>
            <h3 className="h5 mb-1">{packet.title}</h3>
            <p className="mb-0 text-sm text-[var(--text-2)]">
              {packet.student_name}
              {packet.programme ? ` · ${packet.programme}` : ''}
              {packet.supervisor_name ? ` · supervised by ${packet.supervisor_name}` : ''}
            </p>
            <p className="mb-0 font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
              Analysis below is for version {packet.version_number} · uploaded{' '}
              {new Date(packet.uploaded_at).toLocaleString()} · record generated{' '}
              {new Date(packet.generated_at).toLocaleString()}
            </p>
          </header>

          <Section title="Rubric pre-score">
            {!packet.rubric_score ? (
              <Absent>This version was never scored.</Absent>
            ) : (
              <>
                <p className="mb-1 text-sm">
                  <strong>{packet.rubric_score.total_score}/20</strong> — existence{' '}
                  {packet.rubric_score.existence_score}, credibility{' '}
                  {packet.rubric_score.credibility_score}, relevance{' '}
                  {packet.rubric_score.relevance_score}, accuracy{' '}
                  {packet.rubric_score.accuracy_score}
                </p>
                {Object.entries(packet.rubric_score.explanation).map(([key, value]) => (
                  <p className="mb-1 text-xs text-[var(--text-2)]" key={key}>
                    <strong>{key}:</strong> {value}
                  </p>
                ))}
                {packet.rubric_score.overrides.map((override) => (
                  <p className="mb-1 text-xs text-[var(--caution)]" key={override.id}>
                    Supervisor corrected to {override.total_score}/20 — {override.reason}
                  </p>
                ))}
              </>
            )}
          </Section>

          <Section title="Risk and routing">
            {!packet.risk_assessment ? (
              <Absent>This version was never routed.</Absent>
            ) : (
              <>
                <p className="mb-1 text-sm">
                  <strong>{packet.risk_assessment.risk_level} risk</strong> ·{' '}
                  {packet.risk_assessment.routing_decision.replaceAll('_', ' ')} · confidence{' '}
                  {Math.round(packet.risk_assessment.confidence * 100)}%
                </p>
                <p className="mb-1 text-xs text-[var(--text-2)]">
                  {packet.risk_assessment.explanation}
                </p>
                {/* The threshold in force that day. Without it the routing
                    decision cannot be reconstructed once the setting moves. */}
                {packet.risk_assessment.high_confidence_threshold !== null && (
                  <p className="mb-0 font-[family-name:var(--font-mono)] text-[0.68rem] text-[var(--text-3)]">
                    Auto-approval threshold in force:{' '}
                    {packet.risk_assessment.high_confidence_threshold}
                  </p>
                )}
              </>
            )}
          </Section>

          <Section title="References and what was found">
            {!packet.parsed_document ? (
              <Absent>This version was never parsed, so no references were extracted.</Absent>
            ) : (
              <ul className="flex flex-col gap-2">
                {packet.parsed_document.references.map((reference) => (
                  <li
                    className="rounded-[var(--r-sm)] border border-[var(--line)] p-2.5"
                    key={reference.id}
                  >
                    <p className="mb-1 text-sm">{reference.raw_text}</p>
                    <p className="mb-0 font-[family-name:var(--font-mono)] text-[0.68rem] text-[var(--text-2)]">
                      Crossref: {reference.latest_verification?.status ?? 'not checked'}
                      {reference.plausibility_assessment &&
                        ` · existence check: ${reference.plausibility_assessment.status.replaceAll('_', ' ')}`}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <Section title="Expert decisions">
            {packet.decisions.length === 0 ? (
              <Absent>No decision has been recorded on this submission.</Absent>
            ) : (
              packet.decisions.map(({ decision, thesis_version_number }) => (
                <div className="mb-3" key={decision.id}>
                  <p className="mb-1 text-sm">
                    <strong>{decision.decision_type.replaceAll('_', ' ')}</strong> ·{' '}
                    {/* Which version this judged. Without it a decision made on
                        v2 reads as though it judged the current draft. */}
                    {thesis_version_number !== null
                      ? `version ${thesis_version_number}`
                      : 'version not recorded'}{' '}
                    · {new Date(decision.created_at).toLocaleString()}
                    {decision.overrides_routing ? ' · routing overridden' : ''}
                  </p>
                  <p className="mb-1 text-xs text-[var(--text-2)]">{decision.comments}</p>
                  {decision.reference_verdicts.map((verdict) => (
                    <p
                      className="mb-0 font-[family-name:var(--font-mono)] text-[0.68rem] text-[var(--text-3)]"
                      key={verdict.id}
                    >
                      {verdict.verdict} on {verdict.assessed_status ?? 'an unchecked reference'}
                    </p>
                  ))}
                </div>
              ))
            )}
          </Section>

          <Section title="Audit trail">
            <ol className="flex flex-col gap-1">
              {packet.audit_trail.map((entry, index) => (
                <li
                  className="font-[family-name:var(--font-mono)] text-[0.7rem] text-[var(--text-2)]"
                  key={`${entry.entity_id}-${index}`}
                >
                  {new Date(entry.created_at).toLocaleString()} · {entry.action} ·{' '}
                  {/* An automated step and an unattributed one are different
                      things, and the trail should not blur them. */}
                  {entry.actor_name ?? 'no recorded actor'}
                </li>
              ))}
            </ol>
          </Section>
        </article>
      )}
    </Modal>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h4 className="font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
        {title}
      </h4>
      <div className="mt-2">{children}</div>
    </section>
  )
}

/** Absence is part of the record: "never scored" may be what an appeal turns on. */
function Absent({ children }: { children: ReactNode }) {
  return <p className="mb-0 text-sm italic text-[var(--text-3)]">{children}</p>
}
