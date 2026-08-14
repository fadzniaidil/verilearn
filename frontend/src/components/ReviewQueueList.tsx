import type { ReviewQueueSummary } from '../api/review'
import { RiskBadge } from './RiskBadge'

/** Shared review-queue list used on both the supervisor and examiner pages. */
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
    <div className="card">
      <div className="card-header card-heading d-flex justify-content-between align-items-center">
        <h2 className="h5 mb-0">Review Queue</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onRefresh}
          disabled={isLoading}
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body">
        {items.length === 0 ? (
          <p className="text-sm text-secondary mb-0">No pending items loaded.</p>
        ) : (
          items.map((item) => (
            <button
              className="queue-button"
              type="button"
              key={item.id}
              onClick={() => onOpen(item.id)}
              aria-label={`Open review for ${item.title}`}
            >
              <div className="d-flex justify-content-between gap-3">
                <div>
                  <p className="text-sm font-weight-bold mb-1">{item.title}</p>
                  <p className="text-xs text-secondary mb-0">{item.student_name}</p>
                </div>
                <RiskBadge level={item.risk_level} suffix="" />
              </div>
              <p className="text-xs text-secondary mt-2 mb-0">{item.reason}</p>
            </button>
          ))
        )}
      </div>
    </div>
  )
}
