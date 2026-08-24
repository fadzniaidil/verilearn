import type { ReviewQueueSummary } from '../api/review'
import { EmptyState } from './EmptyState'
import { RiskBadge } from './RiskBadge'

/**
 * The routed-case queue, shared by the supervisor and examiner screens.
 * Each row leads with the reason it was routed — that is what the reviewer is
 * deciding about, so it outranks the title in the scan order.
 */
export function ReviewQueueList({
  items,
  isLoading,
  onRefresh,
  onOpen,
}: {
  items: ReviewQueueSummary[]
  isLoading: boolean
  onRefresh: () => void
  onOpen: (itemId: string) => void
}) {
  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
          Review queue
        </h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onRefresh}
          disabled={isLoading}
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="Nothing routed to you"
          copy="Cases arrive here when verification returns an uncertain, conflicting, or risky result. An empty queue means nothing currently needs your judgement."
        />
      ) : (
        <ul className="flex flex-col gap-2">
          {items.map((item) => (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => onOpen(item.id)}
                aria-label={`Open review for ${item.title}`}
                className="w-full cursor-pointer rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] p-3 text-left transition-colors duration-150 hover:border-[var(--line-strong)] hover:bg-[var(--surface-sunken)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--signal)]"
              >
                <div className="flex items-start justify-between gap-3">
                  <p className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                    {item.title}
                  </p>
                  <RiskBadge level={item.risk_level} suffix="" />
                </div>
                <p className="mt-0.5 text-[0.8125rem] text-[var(--text-2)]">
                  {item.student_name}
                </p>
                <p className="mt-2 text-[0.8125rem] leading-snug text-[var(--text-2)]">
                  {item.reason}
                </p>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
