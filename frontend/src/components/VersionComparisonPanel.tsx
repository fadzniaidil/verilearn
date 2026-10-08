import type { ReferenceChange, VersionComparison } from '../api/versions'

/** Reference outcomes, ordered by what a reader needs to see first: what is
 *  still outstanding, then what was fixed, then the bookkeeping. */
const CHANGE_PRESENTATION: Record<
  ReferenceChange['change'],
  { label: string; tone: 'outstanding' | 'good' | 'neutral'; order: number }
> = {
  persisting: { label: 'Still flagged', tone: 'outstanding', order: 0 },
  newly_flagged: { label: 'Newly flagged', tone: 'outstanding', order: 1 },
  added_flagged: { label: 'Added, flagged', tone: 'outstanding', order: 2 },
  resolved: { label: 'Resolved', tone: 'good', order: 3 },
  added_clear: { label: 'Added, checks out', tone: 'good', order: 4 },
  removed: { label: 'Removed', tone: 'neutral', order: 5 },
  unchanged_clear: { label: 'Unchanged', tone: 'neutral', order: 6 },
}

const TONE_CLASS = {
  outstanding: 'border-[var(--caution-line)] bg-[var(--caution-bg)] text-[var(--caution)]',
  good: 'border-[var(--verify-line)] bg-[var(--verify-bg)] text-[var(--verify)]',
  neutral: 'border-[var(--line)] bg-[var(--surface-sunken)] text-[var(--text-2)]',
} as const

/**
 * What the latest revision changed, and what it did not.
 *
 * The second half of the framework's purpose: hallucination is a property of one
 * draft, inattention is a property of a sequence. This shows the sequence.
 *
 * It states observations, never accusations. "Flagged in v2 and unchanged in v3"
 * is something a supervisor can interpret; "you ignored this" is a judgement the
 * system is not entitled to make, and nothing here says it.
 */
export function VersionComparisonPanel({
  comparison,
  audience,
}: {
  comparison: VersionComparison | null
  audience: 'student' | 'supervisor'
}) {
  if (!comparison || !comparison.current) {
    return null
  }

  if (!comparison.previous) {
    return (
      <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-4">
        <h3 className="font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
          Changes since the last version
        </h3>
        <p className="mt-2 mb-0 text-sm text-[var(--text-2)]">
          This is the first analysed version, so there is nothing to compare it with yet.
        </p>
      </section>
    )
  }

  const changes = [...comparison.changes].sort(
    (a, b) => CHANGE_PRESENTATION[a.change].order - CHANGE_PRESENTATION[b.change].order,
  )
  const outstanding = comparison.persisting_after_feedback_count

  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-4">
      <h3 className="font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
        v{comparison.previous.version_number} → v{comparison.current.version_number}
      </h3>

      <p className="mt-2 text-sm text-[var(--text)]">
        <strong>
          {comparison.resolved_count} resolved · {comparison.persisting_count} still flagged ·{' '}
          {comparison.new_count} new
        </strong>
      </p>

      {/* The inattention signal, stated as what it is. The feedback condition is
          spelled out rather than assumed, because a problem the student was never
          told about is not one they ignored. */}
      {comparison.persisting_count > 0 && (
        <p className="mt-1 text-sm text-[var(--text-2)]">
          {comparison.feedback_delivered_between
            ? audience === 'student'
              ? `${outstanding} issue${outstanding === 1 ? '' : 's'} raised in your last round ${outstanding === 1 ? 'is' : 'are'} still flagged in this version.`
              : `${outstanding} issue${outstanding === 1 ? '' : 's'} flagged before the last round of feedback ${outstanding === 1 ? 'is' : 'are'} unchanged in this version.`
            : 'These were already flagged on the previous version, but no feedback was sent between the two uploads.'}
        </p>
      )}

      <ul className="mt-3 flex flex-col gap-2">
        {changes.map((change) => {
          const presentation = CHANGE_PRESENTATION[change.change]
          return (
            <li
              className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] p-2.5"
              key={`${change.previous_reference_id ?? ''}-${change.reference_id ?? ''}`}
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`rounded-[var(--r-sm)] border px-2 py-0.5 font-[family-name:var(--font-mono)] text-[0.68rem] ${TONE_CLASS[presentation.tone]}`}
                >
                  {presentation.label}
                </span>
                {/* A weak match is labelled as weak rather than presented as
                    certain, so a reader can discount it. */}
                {change.match_basis && change.match_basis !== 'doi' && (
                  <span className="font-[family-name:var(--font-mono)] text-[0.68rem] text-[var(--text-3)]">
                    matched on {change.match_basis.replaceAll('_', ' ')}
                  </span>
                )}
              </div>
              <p className="mt-1 mb-0 text-sm text-[var(--text)]">
                {change.title ?? change.raw_text.slice(0, 90)}
              </p>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
