export type WorkflowStep = {
  label: string
  state: string
  complete: boolean
  active: boolean
}

export function WorkflowSteps({ steps }: { steps: WorkflowStep[] }) {
  return (
    <div className="workflow-steps">
      {steps.map((step) => (
        <div
          className={`workflow-step ${step.complete ? 'workflow-step-complete' : ''} ${
            step.active ? 'workflow-step-active' : ''
          }`}
          key={step.label}
        >
          <span className="workflow-step-dot" />
          <span>
            <strong>{step.label}</strong>
            <small>{step.state}</small>
          </span>
        </div>
      ))}
    </div>
  )
}
