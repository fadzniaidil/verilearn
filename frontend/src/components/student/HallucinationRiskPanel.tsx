import type { ReferenceVerificationDetail, VerificationRunResult } from '../../api/submissions'
import { EmptyState } from '../EmptyState'

/**
 * What the AI verification stage actually concluded, said plainly.
 *
 * Two things this panel refuses to do. It never presents a fabrication flag as a
 * verdict — every flag here is routed to a supervisor, and the copy says so. And
 * it never lets a check that failed to run disappear: an unassessed reference is
 * reported as unassessed rather than quietly counted as clean, because a silent
 * gap in verification is the one failure a student cannot see coming.
 */

const STATUS_COPY: Record<string, { label: string; meaning: string; tone: string }> = {
  likely_fabricated: {
    label: 'Looks fabricated',
    meaning:
      'The metadata contradicts itself in a way real publications do not. Check this source exists before resubmitting.',
    tone: 'border-[var(--conflict-line)] bg-[var(--conflict-bg)] text-[var(--conflict)]',
  },
  indeterminate: {
    label: 'Could not tell',
    meaning:
      'Not enough evidence either way. This is the normal answer for books, theses, and journals Crossref does not index — it is not an accusation.',
    tone: 'border-[var(--caution-line)] bg-[var(--caution-bg)] text-[var(--caution)]',
  },
  likely_genuine: {
    label: 'Looks genuine',
    meaning:
      'Not found in Crossref, but the metadata is coherent and the venue is plausible.',
    tone: 'border-[var(--verify-line)] bg-[var(--verify-bg)] text-[var(--verify)]',
  },
}

function signalText(assessment: ReferenceVerificationDetail): string[] {
  const signals = assessment.evidence_json as { signals?: string[] }
  return (signals.signals ?? []).map((signal) => signal.replaceAll('_', ' '))
}

export function HallucinationRiskPanel({ run }: { run: VerificationRunResult }) {
  const { summary } = run
  const flagged = run.plausibility_assessments.filter(
    (item) => item.status === 'likely_fabricated',
  )
  const unassessed = run.plausibility_assessments.filter((item) =>
    item.uncertainty_flags.includes('ai_plausibility_unavailable'),
  )
  const inconclusive = run.plausibility_assessments.filter(
    (item) =>
      item.status === 'indeterminate' &&
      !item.uncertainty_flags.includes('ai_plausibility_unavailable'),
  )
  /* The check may not have run at all — no provider configured, or it failed.
     "No references looked fabricated" would then be a false reassurance about
     sources nobody looked at, so the headline and the empty state both have to
     distinguish "checked and clean" from "never checked". */
  const checkDidNotRun = run.stages_failed.includes('reference_plausibility')
  const uncheckedCount = Math.max(
    0,
    summary.references_total -
      summary.references_confirmed -
      summary.references_assessed_for_fabrication,
  )

  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-1)]">
      <header className="border-b border-[var(--line)] px-5 py-4">
        <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
          AI verification result
        </p>
        <h3 className="mt-1 font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold tracking-tight text-[var(--text)]">
          {summary.references_likely_fabricated > 0
            ? `${summary.references_likely_fabricated} reference${summary.references_likely_fabricated === 1 ? '' : 's'} may not exist`
            : summary.references_total === 0
              ? 'No references were extracted'
              : checkDidNotRun && uncheckedCount > 0
                ? `${uncheckedCount} reference${uncheckedCount === 1 ? '' : 's'} could not be checked`
                : 'No references looked fabricated'}
        </h3>
        <p className="mt-1 max-w-[72ch] text-[0.875rem] leading-relaxed text-[var(--text-2)]">
          Automated checks support your supervisor&rsquo;s review. They do not decide anything on
          their own, and a flag here is a prompt to check a source, not a finding of misconduct.
        </p>
      </header>

      <div className="grid gap-px border-b border-[var(--line)] bg-[var(--line)] sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            label: 'References found',
            value: summary.references_total,
            hint: `${summary.references_confirmed} confirmed in Crossref`,
          },
          {
            label: 'Checked for fabrication',
            value: summary.references_assessed_for_fabrication,
            hint:
              uncheckedCount > 0
                ? `${uncheckedCount} unconfirmed, not checked`
                : 'the ones Crossref could not confirm',
          },
          {
            label: 'Flagged',
            value: summary.references_likely_fabricated,
            hint: 'sent to your supervisor',
          },
          {
            label: 'Claims needing review',
            value: summary.claims_requiring_review,
            hint: `of ${summary.claims_total} claims analysed`,
          },
        ].map((tile) => (
          <div key={tile.label} className="bg-[var(--surface)] px-4 py-3.5">
            <p className="text-[0.8125rem] text-[var(--text-2)]">{tile.label}</p>
            <p
              className={`mt-0.5 font-[family-name:var(--font-ui)] text-xl font-semibold ${
                tile.value === 0 ? 'text-[var(--text-3)]' : 'text-[var(--text)]'
              }`}
            >
              {tile.value}
            </p>
            <p className="mt-0.5 font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
              {tile.hint}
            </p>
          </div>
        ))}
      </div>

      <div className="px-5 py-5">
        {run.stages_failed.length > 0 && (
          <p className="mb-4 rounded-[var(--r-sm)] border border-[var(--caution-line)] bg-[var(--caution-bg)] px-3.5 py-3 text-[0.875rem] leading-relaxed text-[var(--caution)]">
            Some checks did not complete ({run.stages_failed.join(', ').replaceAll('_', ' ')}). This
            draft needs supervisor review whatever the numbers above say.
          </p>
        )}

        {run.plausibility_assessments.length === 0 ? (
          <EmptyState
            title={
              checkDidNotRun
                ? 'The fabrication check did not run'
                : 'Nothing needed the fabrication check'
            }
            copy={
              checkDidNotRun
                ? `${uncheckedCount} reference${uncheckedCount === 1 ? '' : 's'} Crossref could not confirm ${uncheckedCount === 1 ? 'was' : 'were'} left unassessed. That is not a clean result — your supervisor has to check ${uncheckedCount === 1 ? 'it' : 'them'} by hand.`
                : 'Every extracted reference was confirmed against Crossref, so none of them had to be assessed for fabrication. If you expected a source to be checked here, it may not have been extracted from your bibliography at all.'
            }
          />
        ) : (
          <>
            {[
              { items: flagged, heading: 'Flagged for supervisor review' },
              { items: unassessed, heading: 'Not assessed — the check could not run' },
              { items: inconclusive, heading: 'Inconclusive' },
            ]
              .filter((group) => group.items.length > 0)
              .map((group) => (
                <div key={group.heading} className="mb-5 last:mb-0">
                  <h4 className="mb-2 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.12em] text-[var(--text-3)]">
                    {group.heading} · {group.items.length}
                  </h4>
                  <ul className="flex flex-col gap-2">
                    {group.items.map((item) => {
                      const copy = STATUS_COPY[item.status] ?? STATUS_COPY.indeterminate
                      const signals = signalText(item)
                      return (
                        <li
                          key={item.id}
                          className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] px-3.5 py-3"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <span
                              className={`rounded-[var(--r-pill)] border px-2 py-0.5 font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.1em] ${copy.tone}`}
                            >
                              {copy.label}
                            </span>
                            <span className="font-[family-name:var(--font-mono)] text-[0.6875rem] text-[var(--text-3)]">
                              confidence {Math.round(item.confidence * 100)}%
                            </span>
                          </div>
                          <p className="mt-2 text-[0.875rem] leading-relaxed text-[var(--text)]">
                            {item.match_explanation}
                          </p>
                          {signals.length > 0 && (
                            <ul className="mt-2 flex flex-wrap gap-1.5">
                              {signals.map((signal) => (
                                <li
                                  key={signal}
                                  className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-2 py-0.5 font-[family-name:var(--font-mono)] text-[0.625rem] text-[var(--text-2)]"
                                >
                                  {signal}
                                </li>
                              ))}
                            </ul>
                          )}
                          <p className="mt-2 text-[0.75rem] leading-snug text-[var(--text-3)]">
                            {copy.meaning}
                          </p>
                        </li>
                      )
                    })}
                  </ul>
                </div>
              ))}
          </>
        )}

        {run.notes.length > 0 && (
          <ul className="mt-4 flex flex-col gap-1 border-t border-[var(--line)] pt-4">
            {run.notes.map((note) => (
              <li key={note} className="text-[0.8125rem] leading-relaxed text-[var(--text-2)]">
                {note}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
