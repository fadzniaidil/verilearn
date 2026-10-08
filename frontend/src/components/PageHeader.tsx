import type { ReactNode } from 'react'

/**
 * The one header every workspace screen uses. Replaces the old full-width hero
 * card, which spent ~120px on the same boilerplate sentence on every page.
 * Eyebrow names the workspace, title names the job, copy says it in one line.
 * `aside` is for live state that belongs to the screen, not decoration.
 */
export function PageHeader({
  eyebrow,
  title,
  copy,
  aside,
}: {
  eyebrow: string
  title: string
  copy?: string
  aside?: ReactNode
}) {
  return (
    <header className="page-header mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-[var(--line)] pb-5">
      <div className="min-w-0">
        <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
          {eyebrow}
        </p>
        <h2 className="mt-1 font-[family-name:var(--font-ui)] text-2xl font-semibold tracking-tight text-[var(--text)]">
          {title}
        </h2>
        {copy && (
          <p className="mt-1 max-w-[70ch] text-[0.9375rem] text-[var(--text-2)]">
            {copy}
          </p>
        )}
      </div>
      {aside && <div className="shrink-0">{aside}</div>}
    </header>
  )
}
