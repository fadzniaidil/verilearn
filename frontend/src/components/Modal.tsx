import { useEffect, useRef, type ReactNode } from 'react'

/**
 * The app's one dialog shell. Submission is a short, self-contained form, so it
 * belongs in a modal rather than occupying the workspace a student uses to read
 * feedback. Escape and the backdrop both close it; focus moves into the panel
 * on open and returns to the trigger on close, so keyboard users are never
 * dropped behind the overlay.
 */
export function Modal({
  open,
  title,
  description,
  onClose,
  footer,
  children,
  labelledBy = 'app-modal-title',
}: {
  open: boolean
  title: string
  description?: string
  onClose: () => void
  footer?: ReactNode
  children: ReactNode
  labelledBy?: string
}) {
  const panelRef = useRef<HTMLDivElement | null>(null)
  const previouslyFocused = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (!open) return

    previouslyFocused.current = document.activeElement as HTMLElement | null
    const firstField = panelRef.current?.querySelector<HTMLElement>(
      'input, select, textarea, button',
    )
    firstField?.focus()

    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }

    document.addEventListener('keydown', onKeyDown)
    const { overflow } = document.body.style
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = overflow
      previouslyFocused.current?.focus()
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-[1080] flex items-start justify-center overflow-y-auto bg-[rgba(10,20,32,0.55)] px-4 py-8 backdrop-blur-[2px]"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={labelledBy}
        className="w-full max-w-3xl rounded-[var(--r-lg)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-3)]"
      >
        <header className="flex items-start justify-between gap-4 border-b border-[var(--line)] px-6 py-5">
          <div className="min-w-0">
            <h2
              id={labelledBy}
              className="font-[family-name:var(--font-ui)] text-lg font-semibold tracking-tight text-[var(--text)]"
            >
              {title}
            </h2>
            {description && (
              <p className="mt-1 max-w-[64ch] text-[0.875rem] leading-relaxed text-[var(--text-2)]">
                {description}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="mb-0 shrink-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-2.5 py-1 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)]"
          >
            Esc
          </button>
        </header>
        <div className="px-6 py-5">{children}</div>
        {footer && (
          <footer className="flex flex-wrap items-center justify-end gap-2 border-t border-[var(--line)] bg-[var(--surface-sunken)] px-6 py-4">
            {footer}
          </footer>
        )}
      </div>
    </div>
  )
}
