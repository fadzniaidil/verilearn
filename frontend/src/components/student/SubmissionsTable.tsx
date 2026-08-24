import type { SubmissionDetail } from '../../api/submissions'
import { EmptyState } from '../EmptyState'
import { FlowRail } from '../FlowRail'
import {
  formatDateTime,
  formatRelative,
  TONE_CLASSES,
  type SubmissionFlow,
} from '../../lib/submissionFlow'

/**
 * The student's ledger. One row per thesis, because a student may be running
 * more than one — and because the revision count only means something when it
 * sits next to the drafts it belongs to.
 *
 * Every row answers the same four questions in the same order: what is it,
 * where is it in the loop, how many rounds has it taken, and what happens next.
 * "Rounds" is deliberately explicit rather than a version number: v3 tells a
 * student nothing, "2 revisions · 2 reviews" tells them how much work the draft
 * has already absorbed — and shows the supervisor the same figure.
 */
export function SubmissionsTable({
  flows,
  selectedId,
  isLoading,
  onSelect,
  onNewSubmission,
  onRefresh,
}: {
  flows: SubmissionFlow[]
  selectedId: string | null
  isLoading: boolean
  onSelect: (submission: SubmissionDetail) => void
  onNewSubmission: () => void
  onRefresh: () => void
}) {
  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-1)]">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] px-5 py-4">
        <div>
          <h3 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold tracking-tight text-[var(--text)]">
            My thesis submissions
          </h3>
          <p className="mt-0.5 text-[0.8125rem] text-[var(--text-2)]">
            {flows.length === 0
              ? isLoading
              ? 'Loading…'
              : 'Nothing submitted yet.'
              : `${flows.length} submission${flows.length === 1 ? '' : 's'} · ${
                  flows.filter((flow) => flow.isOpen).length
                } still in the cycle`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onRefresh}
            disabled={isLoading}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)] disabled:opacity-50"
          >
            {isLoading ? 'Refreshing…' : 'Refresh'}
          </button>
          <button
            type="button"
            onClick={onNewSubmission}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--ink-800)] bg-[var(--ink-800)] px-3.5 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-inverse)] transition-opacity duration-[var(--dur)] hover:opacity-90"
          >
            New submission
          </button>
        </div>
      </header>

      {flows.length === 0 && isLoading ? (
        /* Loading and empty are different states. Without this branch a slow
           list load shows "No submissions yet" — telling a student their work
           is gone while it is still being fetched. */
        <div className="px-5 py-5">
          <p className="text-[0.875rem] text-[var(--text-2)]" role="status">
            Loading your submissions…
          </p>
        </div>
      ) : flows.length === 0 ? (
        <div className="px-5 py-5">
          <EmptyState
            title="No submissions yet"
            copy="Create a submission to start the verification cycle. You upload a draft, the system checks its references and claims, and your supervisor reviews anything that looks risky."
            action={
              <button
                type="button"
                onClick={onNewSubmission}
                className="mb-0 rounded-[var(--r-sm)] border border-[var(--ink-800)] bg-[var(--ink-800)] px-3.5 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-inverse)]"
              >
                New submission
              </button>
            }
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[54rem] border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--line)] bg-[var(--surface-sunken)]">
                {['Thesis', 'Stage in cycle', 'Rounds', 'Last activity', 'Next step', ''].map(
                  (heading) => (
                    <th
                      key={heading}
                      scope="col"
                      className="px-4 py-2.5 font-[family-name:var(--font-mono)] text-[0.6875rem] font-medium uppercase tracking-[0.12em] text-[var(--text-3)]"
                    >
                      {heading}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {flows.map((flow) => {
                const isSelected = flow.submission.id === selectedId

                return (
                  <tr
                    key={flow.submission.id}
                    aria-selected={isSelected}
                    className={`border-b border-[var(--line)] align-top transition-colors duration-[var(--dur)] last:border-b-0 ${
                      isSelected
                        ? 'bg-[var(--signal-bg)] shadow-[inset_3px_0_0_var(--signal)]'
                        : 'hover:bg-[var(--surface-sunken)]'
                    }`}
                  >
                    <td className="px-4 py-3.5">
                      <button
                        type="button"
                        onClick={() => onSelect(flow.submission)}
                        className="mb-0 max-w-[24rem] bg-transparent p-0 text-left"
                      >
                        <span className="block font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)] underline-offset-2 hover:underline">
                          {flow.submission.title}
                        </span>
                      </button>
                      <span className="mt-0.5 block font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
                        {flow.submission.programme || 'No programme'} ·{' '}
                        {flow.submission.supervisor_name ?? 'Unassigned supervisor'}
                      </span>
                    </td>

                    <td className="px-4 py-3.5">
                      <FlowRail stage={flow.stage} />
                    </td>

                    <td className="px-4 py-3.5">
                      <span className="font-[family-name:var(--font-mono)] text-[0.875rem] font-medium text-[var(--text)]">
                        v{Math.max(1, flow.versionCount)}
                      </span>
                      <span className="mt-0.5 block text-[0.75rem] leading-snug text-[var(--text-2)]">
                        {flow.revisionCount} revision{flow.revisionCount === 1 ? '' : 's'}
                        <br />
                        {flow.reviewRounds} supervisor review
                        {flow.reviewRounds === 1 ? '' : 's'}
                      </span>
                    </td>

                    <td className="px-4 py-3.5">
                      <span className="block text-[0.8125rem] text-[var(--text)]">
                        {formatRelative(flow.lastActivityAt)}
                      </span>
                      <span className="mt-0.5 block font-[family-name:var(--font-mono)] text-[0.6875rem] text-[var(--text-3)]">
                        {formatDateTime(flow.lastActivityAt)}
                      </span>
                    </td>

                    <td className="px-4 py-3.5">
                      <span
                        className={`inline-block rounded-[var(--r-sm)] border px-2 py-1 text-[0.75rem] leading-snug ${
                          TONE_CLASSES[flow.awaitingStudent ? 'active' : flow.definition.tone]
                        }`}
                      >
                        {flow.awaitingStudent ? 'Your move' : 'Waiting on supervisor'}
                      </span>
                      <span className="mt-1 block max-w-[18rem] text-[0.75rem] leading-snug text-[var(--text-2)]">
                        {flow.nextAction}
                      </span>
                    </td>

                    <td className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={() => onSelect(flow.submission)}
                        className="mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 py-1.5 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)]"
                      >
                        {isSelected ? 'Viewing' : 'Open'}
                      </button>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
