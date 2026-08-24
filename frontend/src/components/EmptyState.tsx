import type { ReactNode } from 'react'

/**
 * An empty screen is an invitation to act, not a dead end. Every "nothing here
 * yet" surface says what the state means and what to do about it — or, when the
 * user genuinely cannot act (an examiner waiting on routing), says who does.
 */
export function EmptyState({
  title,
  copy,
  action,
}: {
  title: string
  copy: string
  action?: ReactNode
}) {
  return (
    <div className="rounded-[var(--r-md)] border border-dashed border-[var(--line-strong)] bg-[var(--surface-sunken)] px-5 py-6">
      <p className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
        {title}
      </p>
      <p className="mt-1 max-w-[52ch] text-[0.875rem] leading-relaxed text-[var(--text-2)]">
        {copy}
      </p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}
