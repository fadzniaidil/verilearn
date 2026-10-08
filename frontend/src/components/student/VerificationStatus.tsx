import type { ThesisVersion } from '../../api/submissions'

/**
 * What the automatic hallucination check is doing to this draft.
 *
 * The check now starts on its own when a version is uploaded, which means the
 * student never presses anything — so without this they would have no way to
 * tell a finished check from one that never ran. That distinction is the whole
 * point of the product: an unchecked draft must never read as a clean one.
 *
 * Each state says what happened and what the student should do about it. None
 * of them claims the draft is sound: this reports whether the *check* ran, and
 * the academic judgement stays with the supervisor.
 */
export function VerificationStatus({ version }: { version: ThesisVersion | null }) {
  if (!version) return null

  const state = version.verification_state

  // Uploaded before automatic checking existed. Saying nothing would be the
  // honest-looking option and the wrong one - "no news" reads as "all clear".
  if (state === 'not_started') {
    return (
      <Row tone="muted" label="Not checked automatically">
        This version predates automatic checking, or the check was never started.
        Nothing here says whether its sources are sound.
      </Row>
    )
  }

  if (state === 'queued' || state === 'running') {
    return (
      <Row tone="busy" label={state === 'queued' ? 'Check queued' : 'Checking now'}>
        Claude is checking this draft&rsquo;s references and claims. This usually takes
        under a minute — you can leave this page and come back.
      </Row>
    )
  }

  if (state === 'failed') {
    return (
      <Row tone="alert" label="The check could not run">
        {version.verification_error ??
          'The automated check could not complete. This draft has not been verified.'}{' '}
        Your supervisor has been notified and will review it.
      </Row>
    )
  }

  // Complete, but some stage inside the run did not execute. Reported as its
  // own case rather than folded into success: a partial check is not a clean
  // bill of health, and the supervisor is already looking at it.
  if (version.verification_error) {
    return (
      <Row tone="alert" label="Checked, with gaps">
        {version.verification_error}
      </Row>
    )
  }

  return (
    <Row tone="done" label="Check complete">
      Claude has checked this draft&rsquo;s references and claims. Read the findings
      below — a completed check is not an approval, and your supervisor decides.
    </Row>
  )
}

const TONES = {
  muted: 'border-[var(--line)] bg-[var(--surface-sunken)] text-[var(--text-2)]',
  busy: 'border-[var(--signal)] bg-[var(--signal-bg)] text-[var(--text)]',
  done: 'border-[var(--line)] bg-[var(--surface-sunken)] text-[var(--text)]',
  alert: 'border-[var(--caution,#b45309)] bg-[var(--surface-sunken)] text-[var(--text)]',
} as const

function Row({
  tone,
  label,
  children,
}: {
  tone: keyof typeof TONES
  label: string
  children: React.ReactNode
}) {
  return (
    <div
      className={`rounded-[var(--r-sm)] border px-4 py-3 ${TONES[tone]}`}
      role="status"
      // Announced when it changes: the student did not press anything to start
      // this, so a screen reader user has no other cue that it finished.
      aria-live="polite"
    >
      <p className="mb-1 flex items-center gap-2 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em]">
        {tone === 'busy' && (
          <span
            aria-hidden="true"
            className="inline-block h-2 w-2 animate-pulse rounded-full bg-[var(--signal)]"
          />
        )}
        {label}
      </p>
      <p className="mb-0 max-w-[70ch] text-[0.8125rem] leading-relaxed">{children}</p>
    </div>
  )
}
