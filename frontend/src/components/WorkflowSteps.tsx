import type { CSSProperties } from 'react'

export type WorkflowStep = {
  label: string
  state: string
  complete: boolean
  active: boolean
}

/**
 * The cycle rail. On the login screen the six-stage loop is a static ledger;
 * inside the workspace it becomes live state — the same numbered vocabulary,
 * now showing where this user's work actually sits. Numbering is meaningful
 * here: the stages are an ordered loop, and stage order is what the reader
 * needs to know. State is never colour alone — every step carries its own
 * word ("done", "next", "waiting").
 */
export function WorkflowSteps({ steps }: { steps: WorkflowStep[] }) {
  return (
    <ol
      className="cycle-progress"
      style={{ '--step-count': steps.length } as CSSProperties}
      aria-label="Workflow progress"
    >
      {steps.map((step, index) => {
        return (
          <li
            key={step.label}
            aria-current={step.active ? 'step' : undefined}
            data-active={step.active}
            data-complete={step.complete}
          >
            <span
              className="cycle-number"
              aria-hidden="true"
            >
              {step.complete ? '✓' : String(index + 1).padStart(2, '0')}
            </span>
            <span className="min-w-0">
              <span className="cycle-label">
                {step.label}
              </span>
              <span
                className="cycle-state"
              >
                {step.state}
              </span>
            </span>
          </li>
        )
      })}
    </ol>
  )
}
