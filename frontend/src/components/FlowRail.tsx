import { FLOW_RAIL, railIndex, stageDefinition, type FlowStage } from '../lib/submissionFlow'

/**
 * The loop, drawn small enough to sit inside a table row. Four segments —
 * submitted, analyzing, review, revision — plus a terminal cap. Revision is the
 * last segment because stage 6 re-enters stage 1: a filled rail that ends on
 * "revision needed" means the cycle is about to start again, not that it stopped.
 *
 * Colour never carries the state alone; the stage name is printed underneath.
 */
export function FlowRail({
  stage,
  compact = false,
}: {
  stage: FlowStage
  compact?: boolean
}) {
  const current = railIndex(stage)
  const definition = stageDefinition(stage)
  const isTerminal = stage === 'approved' || stage === 'rejected'

  return (
    <div className="min-w-[8.5rem]">
      <ol className="flex items-center gap-1" aria-label={`Stage: ${definition.label}`}>
        {FLOW_RAIL.map((railStage, index) => {
          const passed = index < current
          const isCurrent = index === current
          const fill = isTerminal
            ? stage === 'approved'
              ? 'bg-[var(--verify)]'
              : 'bg-[var(--conflict)]'
            : isCurrent
              ? 'bg-[var(--signal)]'
              : passed
                ? 'bg-[var(--ink-600)]'
                : 'bg-[var(--line)]'

          return (
            <li
              key={railStage}
              title={stageDefinition(railStage).label}
              className={`h-1.5 flex-1 rounded-[var(--r-pill)] ${fill}`}
            />
          )
        })}
      </ol>
      <p
        className={`mt-1.5 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] ${
          stage === 'approved'
            ? 'text-[var(--verify)]'
            : stage === 'rejected'
              ? 'text-[var(--conflict)]'
              : stage === 'revision' || stage === 'review'
                ? 'text-[var(--caution)]'
                : 'text-[var(--text-2)]'
        }`}
      >
        {definition.label}
      </p>
      {!compact && (
        <p className="mt-0.5 text-[0.75rem] leading-snug text-[var(--text-3)]">
          {definition.meaning}
        </p>
      )}
    </div>
  )
}
