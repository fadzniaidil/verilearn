import type { ReviewQueueSummary } from '../api/review'
import { DataTable, type DataTableColumn } from './DataTable'
import { EmptyState } from './EmptyState'
import { RiskBadge } from './RiskBadge'

/**
 * The routed-case queue, shared by the supervisor and examiner screens.
 *
 * Every row here is a case waiting on a human, so the queue is the closest
 * thing this product has to a to-do list — and it grows with the cohort. The
 * table's default order puts the newest work first. A supervisor can still sort
 * any other column when they need to work by priority, score, or student.
 *
 * The reason a case was routed stays on the row. It is what the reviewer is
 * actually deciding about, so it outranks the title in the scan order.
 */
export function ReviewQueueList({
  items,
  isLoading,
  onRefresh,
  onOpen,
  openItemId = null,
}: {
  items: ReviewQueueSummary[]
  isLoading: boolean
  onRefresh: () => void
  onOpen: (itemId: string) => void
  /** The case currently open beside the queue, highlighted so a reviewer can
   *  tell at a glance which row the evidence below belongs to. */
  openItemId?: string | null
}) {
  const columns: DataTableColumn<ReviewQueueSummary>[] = [
    {
      key: 'title',
      header: 'Thesis',
      value: (item) => item.title,
      render: (item) => (
        <div className="min-w-[14rem]">
          <button type="button" className="review-case-link" onClick={(event) => { event.stopPropagation(); onOpen(item.id) }} aria-label={`Review ${item.title}`}>
            {item.title}
          </button>
          <p className="mt-0.5 mb-0 text-[0.8125rem] text-[var(--text-2)]">
            {item.student_name}
            {/* An adviser must be able to tell, before opening a case, that the
                decision is not theirs to record. */}
            {item.viewer_role === 'co' && (
              <span className="ml-2 rounded-[var(--r-sm)] border border-[var(--line)] px-1.5 py-0.5 text-[0.6875rem] uppercase tracking-wide text-[var(--text-2)]">
                Advising
              </span>
            )}
          </p>
        </div>
      ),
    },
    {
      key: 'risk',
      header: 'Risk',
      // Sorted by band, not alphabetically: "high, medium, low" is the order a
      // reviewer means, and by name it would read "high, low, medium".
      value: (item) => RISK_ORDER[item.risk_level] ?? 99,
      render: (item) => (
        <div className="min-w-[6.5rem]">
          <RiskBadge level={item.risk_level} suffix="" />
          {item.priority === 'high' && (
            <p className="mt-1 mb-0 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--conflict)]">
              Prioritised
            </p>
          )}
        </div>
      ),
    },
    {
      key: 'score',
      header: 'Score',
      align: 'right',
      value: (item) => item.total_score,
      render: (item) => (
        <div className="font-[family-name:var(--font-mono)] text-[0.8125rem] text-[var(--text-2)]">
          {item.total_score}/20
          <p className="mt-0.5 mb-0 text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
            {/* Confidence sits under the score because the two are read
                together: a high score at low confidence is not an approval. */}
            {Math.round(item.confidence * 100)}% conf
          </p>
        </div>
      ),
    },
    {
      key: 'reason',
      header: 'Why it was routed',
      value: (item) => item.reason,
      render: (item) => (
        <p className="mb-0 min-w-[12rem] max-w-[26rem] text-[0.8125rem] leading-snug text-[var(--text-2)]">
          {item.reason}
        </p>
      ),
    },
    {
      key: 'submitted',
      header: 'Routed',
      value: (item) => new Date(item.created_at).getTime(),
      render: (item) => (
        <time
          dateTime={item.created_at}
          className="whitespace-nowrap text-[0.8125rem] text-[var(--text-2)]"
        >
          {new Date(item.created_at).toLocaleString(undefined, {
            dateStyle: 'medium',
            timeStyle: 'short',
          })}
        </time>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      value: (item) => item.status,
      render: (item) => (
        <span className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-2)]">
          {item.status.replace('_', ' ')}
        </span>
      ),
    },
  ]

  return (
    <DataTable
      title="Review queue"
      caption="Cases routed for human judgement"
      columns={columns}
      rows={items}
      getRowId={(item) => item.id}
      initialSortKey="submitted"
      initialSortDirection="desc"
      isLoading={isLoading}
      searchPlaceholder="Search thesis, student or reason"
      noMatchCopy="No routed case matches your search."
      onRowClick={(item) => onOpen(item.id)}
      selectedRowId={openItemId}
      emptyState={
        <EmptyState
          title="Nothing routed to you"
          copy="Cases arrive here when verification returns an uncertain, conflicting, or risky result. An empty queue means nothing currently needs your judgement."
        />
      }
      actions={
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onRefresh}
          disabled={isLoading}
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      }
    />
  )
}

const RISK_ORDER: Record<string, number> = { high: 0, medium: 1, low: 2 }
