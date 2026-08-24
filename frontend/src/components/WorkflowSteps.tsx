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
      className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4"
      aria-label="Workflow progress"
    >
      {steps.map((step, index) => {
        const tone = step.active
          ? 'border-[var(--ink-800)] bg-[var(--surface)] shadow-[inset_3px_0_0_var(--ink-800),var(--shadow-1)]'
          : step.complete
            ? 'border-[var(--verify-line)] bg-[var(--verify-bg)]'
            : 'border-[var(--line)] bg-[var(--surface-sunken)]'

        return (
          <li
            key={step.label}
            aria-current={step.active ? 'step' : undefined}
            className={`flex items-baseline gap-2.5 rounded-[var(--r-md)] border px-3.5 py-3 ${tone}`}
          >
            <span
              className={`font-[family-name:var(--font-mono)] text-[0.6875rem] ${
                step.complete ? 'text-[var(--verify)]' : 'text-[var(--text-3)]'
              }`}
            >
              {String(index + 1).padStart(2, '0')}
            </span>
            <span className="min-w-0">
              <span className="block font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                {step.label}
              </span>
              <span
                className={`block font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.12em] ${
                  step.complete
                    ? 'text-[var(--verify)]'
                    : step.active
                      ? 'text-[var(--signal)]'
                      : 'text-[var(--text-3)]'
                }`}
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
