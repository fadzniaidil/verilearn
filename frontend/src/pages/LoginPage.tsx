import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ProjectLogo } from '../components/ProjectLogo'

import type { UserRole } from '../api/auth'
import { getRoleOption, roleOptions } from '../constants/roles'
import type { ApiState } from '../types'

const previewHighlights = [
  { icon: '✓', title: 'Sources, connected', body: 'Trace a citation back to its evidence.' },
  { icon: '↗', title: 'People, in the loop', body: 'Resolve uncertainty with your supervisor.' },
  { icon: '◎', title: 'Risks, surfaced early', body: 'See which claims need a closer look.' },
  { icon: '✎', title: 'Feedback, explained', body: 'Know why a reference was flagged.' },
  { icon: '↻', title: 'Revisions, recorded', body: 'Every draft is kept as its own version.' },
  { icon: '⌘', title: 'Decisions, audited', body: 'Supervisor judgements stay on the record.' },
]

/* The six stages of the VERILEARN loop. Stage 06 re-enters stage 01, which is
   why these are numbered: the order carries meaning the reader needs. */
const cycleStages = [
  'Student submission',
  'AI verification',
  'Reference crawl',
  'Risk routing',
  'Supervisor review',
  'Reflection and revision',
]

const apiStatusLabel: Record<ApiState['status'], string> = {
  checking: 'Checking',
  connected: 'Connected',
  offline: 'Offline',
}

const apiStatusDot: Record<ApiState['status'], string> = {
  checking: 'bg-[var(--text-3)]',
  connected: 'bg-[var(--verify)]',
  offline: 'bg-[var(--caution)]',
}

export function LoginPage({
  apiState,
  loginRole,
  setLoginRole,
  loginUsername,
  setLoginUsername,
  loginPassword,
  setLoginPassword,
  isLoggingIn,
  message,
  onLogin,
}: {
  apiState: ApiState
  loginRole: UserRole
  setLoginRole: (role: UserRole) => void
  loginUsername: string
  setLoginUsername: (value: string) => void
  loginPassword: string
  setLoginPassword: (value: string) => void
  isLoggingIn: boolean
  message: string | null
  onLogin: (event: FormEvent<HTMLFormElement>) => void
}) {
  const selectedRole = getRoleOption(loginRole)
  const [showPassword, setShowPassword] = useState(false)
  const tickerRef = useRef<HTMLDivElement>(null)
  const tickerPaused = useRef(false)

  // Slowly auto-scroll the highlights; the list is rendered twice, so wrapping
  // at the halfway point is seamless. Hover, touch, or focus pauses it so the
  // user can scroll by hand. Skipped entirely under reduced motion.
  useEffect(() => {
    const ticker = tickerRef.current
    if (!ticker) return
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let frame = 0
    let last = performance.now()
    let position = ticker.scrollTop
    const step = (now: number) => {
      const elapsed = now - last
      last = now
      const half = ticker.scrollHeight / 2
      if (tickerPaused.current) {
        position = ticker.scrollTop
      } else {
        position += elapsed * 0.02 // ~20px per second
        if (position >= half) position -= half
        ticker.scrollTop = position
      }
      if (ticker.scrollTop >= half) {
        position = ticker.scrollTop - half
        ticker.scrollTop = position
      }
      frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [])

  return (
    <main className="auth-page min-h-screen">
      <div className="auth-frame">
        <header className="auth-masthead">
          <a className="auth-wordmark" href="/" aria-label="VERILEARN home">
            <ProjectLogo />
          </a>
          <p className="auth-masthead-note">Academic verification workspace</p>
        </header>

        <div className="auth-layout">
          <section className="auth-hero-band" aria-labelledby="auth-title">
            <div className="auth-hero-copy">
              <p className="auth-eyebrow">Thoughtful research. Human judgement.</p>
              <h1 id="auth-title">Good research.<br /><em>Clearer evidence.</em></h1>
              <p className="auth-intro">
                A shared space to check your sources, learn from feedback,
                and move your next draft forward.
              </p>
            </div>

            <div className="evidence-preview" aria-label="How VERILEARN supports your research">
              <div className="preview-document">
                <span className="preview-document-icon" aria-hidden>↗</span>
                <div><span className="preview-kicker">Every draft has a story</span><h2>Make the evidence part of it.</h2></div>
                <div className="preview-lines" aria-hidden><i /><i /><i /></div>
                <div
                  ref={tickerRef}
                  className="preview-ticker"
                  tabIndex={0}
                  aria-label="What VERILEARN helps with"
                  onMouseEnter={() => { tickerPaused.current = true }}
                  onMouseLeave={() => { tickerPaused.current = false }}
                  onTouchStart={() => { tickerPaused.current = true }}
                  onTouchEnd={() => { tickerPaused.current = false }}
                  onFocus={() => { tickerPaused.current = true }}
                  onBlur={() => { tickerPaused.current = false }}
                >
                  {/* Rendered twice so the auto-scroll can wrap without a visible jump. */}
                  {[...previewHighlights, ...previewHighlights].map((item, index) => (
                    <div
                      key={index}
                      className="preview-annotation"
                      aria-hidden={index >= previewHighlights.length || undefined}
                    >
                      <span aria-hidden>{item.icon}</span>
                      <div><strong>{item.title}</strong><p>{item.body}</p></div>
                    </div>
                  ))}
                </div>
              </div>
              <p className="preview-caption">Your work. Your progress. A record of every revision.</p>
            </div>
            <details className="auth-cycle-wrap">
              <summary>Explore the learning cycle <span aria-hidden>＋</span></summary>
              <div className="auth-cycle-heading">
                <span>Verification cycle</span>
                <span>01—06</span>
              </div>
              <ol className="auth-ledger" aria-label="The six-stage verification cycle">
              {cycleStages.map((stage, index) => (
                <li key={stage} className="auth-ledger-row">
                  <span className="font-[family-name:var(--font-mono)] text-[0.6875rem] text-white/40">
                    {String(index + 1).padStart(2, '0')}
                  </span>
                  <span className="text-[0.9375rem] text-white/85">{stage}</span>
                </li>
              ))}
              <li aria-hidden className="auth-ledger-return">
                <span className="font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.16em] text-white/45">
                  returns to 01
                </span>
              </li>
              </ol>
            </details>

            <footer className="auth-hero-footer">
              <p>Flagged and uncertain work is always routed to a person for review.</p>
              <p className="auth-api-state">
                <span aria-hidden className={`auth-api-dot ${apiStatusDot[apiState.status]}`} />
                Workspace {apiStatusLabel[apiState.status].toLowerCase()}
              </p>
            </footer>
          </section>

          <section className="auth-signin" aria-labelledby="signin-title">
            <header className="auth-signin-header">
              <p className="auth-eyebrow">Your research workspace</p>
              <h2 id="signin-title">Welcome back</h2>
              <p>Pick your role and continue where you left off.</p>
            </header>

            <div key={loginRole} className="auth-selected-role" aria-live="polite">
            <span className={`role-mark ${selectedRole.accent}`}>
              {selectedRole.initials}
            </span>
            <div>
              <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
                {selectedRole.title} workspace
              </p>
              <p className="auth-selected-role-name">
                {selectedRole.description}
              </p>
            </div>
            </div>

            <form onSubmit={onLogin} className="auth-form">
            <fieldset className="border-0 p-0">
              <legend className="auth-fieldset-title">
                Choose a role
              </legend>
              <p className="auth-fieldset-help">
                Demo credentials are filled in for each workspace.
              </p>
              <div className="auth-role-grid">
                {roleOptions.map((option) => (
                  <label key={option.role} className="auth-role-tile">
                    <input
                      type="radio"
                      name="login-role"
                      className="peer sr-only"
                      value={option.role}
                      checked={loginRole === option.role}
                      onChange={() => {
                        setLoginRole(option.role)
                        setLoginUsername(option.demoUsername)
                        setLoginPassword(option.demoPassword)
                      }}
                    />
                    <span className="auth-role-tile-body">
                      <span className={`role-mark role-mark-sm ${option.accent}`}>
                        {option.initials}
                      </span>
                      <span className="min-w-0">
                        <span className="block font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                          {option.title}
                        </span>
                      </span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="auth-credentials">
              <div>
                <label className="form-label" htmlFor="login-username">
                  Username
                </label>
                <input
                  id="login-username"
                  className="form-control"
                  type="text"
                  autoComplete="username"
                  required
                  value={loginUsername}
                  onChange={(event) => setLoginUsername(event.target.value)}
                />
              </div>
              <div>
                <label className="form-label" htmlFor="login-password">
                  Password
                </label>
                <div className="password-field"><input
                  id="login-password"
                  className="form-control"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  required
                  value={loginPassword}
                  onChange={(event) => setLoginPassword(event.target.value)}
                /><button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>{showPassword ? 'Hide' : 'Show'}</button></div>
              </div>
            </div>

              {message && (
              <p
                role="alert"
                className="rounded-[var(--r-sm)] border border-[var(--caution-line)] bg-[var(--caution-bg)] px-3 py-2 text-[0.875rem] text-[var(--caution)]"
              >
                {message}
              </p>
            )}

              <button className="auth-submit" type="submit" disabled={isLoggingIn}>
                {isLoggingIn ? 'Signing in...' : `Enter ${selectedRole.title} workspace`}
                <span aria-hidden>→</span>
              </button>
            </form>
          </section>
        </div>
      </div>
    </main>
  )
}
