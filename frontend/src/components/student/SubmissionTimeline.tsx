import { formatDateTime, TONE_CLASSES, type SubmissionFlow } from '../../lib/submissionFlow'

/**
 * The revision record, in the order it happened. Student uploads and supervisor
 * decisions are interleaved on one rail so both sides read the same history:
 * how many times the draft came back, what was asked for each time, and how
 * long each round took. Nothing is ever rewritten here — a resubmission adds an
 * entry, it does not replace one.
 */
export function SubmissionTimeline({ flow }: { flow: SubmissionFlow }) {
  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-1)]">
      <header className="flex flex-wrap items-baseline justify-between gap-3 border-b border-[var(--line)] px-5 py-4">
        <h3 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold tracking-tight text-[var(--text)]">
          Revision history
        </h3>
        <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.12em] text-[var(--text-3)]">
          {flow.revisionCount} revision{flow.revisionCount === 1 ? '' : 's'} ·{' '}
          {flow.reviewRounds} review{flow.reviewRounds === 1 ? '' : 's'}
        </p>
      </header>

      <div className="px-5 py-5">
        {flow.timeline.length === 0 ? (
          <p className="text-[0.875rem] text-[var(--text-2)]">
            Nothing has happened on this submission yet. Upload a draft file to record version 1.
          </p>
        ) : (
          <ol className="relative ml-2 border-l border-[var(--line)] pl-5">
            {flow.timeline.map((event) => (
              <li key={event.id} className="relative pb-5 last:pb-0">
                <span
                  aria-hidden="true"
                  className={`absolute -left-[1.6875rem] top-1 h-2.5 w-2.5 rounded-full border-2 border-[var(--surface)] ${
                    event.tone === 'verify'
                      ? 'bg-[var(--verify)]'
                      : event.tone === 'conflict'
                        ? 'bg-[var(--conflict)]'
                        : event.tone === 'caution'
                          ? 'bg-[var(--caution)]'
                          : event.kind === 'version'
                            ? 'bg-[var(--signal)]'
                            : 'bg-[var(--line-strong)]'
                  }`}
                />
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                    {event.title}
                  </span>
                  <span
                    className={`rounded-[var(--r-pill)] border px-2 py-0.5 font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.1em] ${
                      TONE_CLASSES[event.tone]
                    }`}
                  >
                    {event.actor}
                  </span>
                </div>
                <p className="mt-0.5 font-[family-name:var(--font-mono)] text-[0.6875rem] text-[var(--text-3)]">
                  {formatDateTime(event.at)}
                </p>
                <p className="mt-1 max-w-[72ch] text-[0.875rem] leading-relaxed text-[var(--text-2)]">
                  {event.detail}
                </p>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  )
}
