import type { FormEvent } from 'react'

import type { UserRole } from '../api/auth'
import { getRoleOption, roleOptions } from '../constants/roles'
import type { ApiState } from '../types'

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

  return (
    <main className="min-h-screen bg-[var(--paper)] p-4 sm:p-6 lg:p-8">
      <div className="mx-auto grid w-full max-w-6xl gap-4 lg:min-h-[calc(100vh-4rem)] lg:grid-cols-12 lg:gap-6">
        {/* ---- Ledger panel: system chrome, cool ink ---- */}
        <section className="flex flex-col justify-between gap-10 rounded-2xl bg-[var(--ink-900)] p-7 text-[var(--text-inverse)] sm:p-9 order-2 lg:order-1 lg:col-span-5">
          <div>
            <p className="mb-4 font-[family-name:var(--font-mono)] text-xs uppercase tracking-[0.18em] text-white/45">
              AI learning cycle
            </p>
            <h1 className="font-[family-name:var(--font-ui)] text-4xl font-semibold leading-none tracking-tight text-white sm:text-5xl">
              VERILEARN
            </h1>
            <p className="mt-4 max-w-[42ch] text-[0.9375rem] leading-relaxed text-white/70">
              Human-in-the-loop verification for thesis drafts. Every claim and
              every source keeps an audit trail.
            </p>
          </div>

          {/* Signature: the loop as an audit ledger, with the return line drawn. */}
          <div className="flex-1">
            <ol className="auth-ledger mt-8" aria-label="The six-stage verification cycle">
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
          </div>

          <div className="border-t border-white/10 pt-5">
            <p className="mb-4 max-w-[46ch] border-l-2 border-[var(--verify)] pl-4 text-[0.875rem] leading-relaxed text-white/75">
              Uncertain, medium-risk, high-risk, and conflicting cases stay
              routed to human review.
            </p>
            <p className="flex items-center gap-2 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-white/50">
              <span
                aria-hidden
                className={`inline-block size-1.5 rounded-full ${apiStatusDot[apiState.status]}`}
              />
              API {apiStatusLabel[apiState.status]}
              {apiState.status === 'connected' && ` · ${apiState.data.service}`}
            </p>
          </div>
        </section>

        {/* ---- Sign-in card ---- */}
        <section className="flex flex-col justify-center rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-7 shadow-[var(--shadow-2)] sm:p-9 order-1 lg:order-2 lg:col-span-7">
          <header className="mb-7 flex items-center gap-3">
            <span className={`role-mark ${selectedRole.accent}`}>
              {selectedRole.initials}
            </span>
            <div>
              <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
                Signing in as
              </p>
              <h2 className="font-[family-name:var(--font-ui)] text-xl font-semibold text-[var(--text)]">
                {selectedRole.title}
              </h2>
            </div>
          </header>

          <form onSubmit={onLogin} className="flex flex-col gap-6">
            <fieldset className="border-0 p-0">
              <legend className="mb-1 font-[family-name:var(--font-ui)] text-sm font-semibold text-[var(--text)]">
                Choose a role
              </legend>
              <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]">
                Picking a role opens its dashboard and fills the matching test
                account. Production identity is still being designed.
              </p>
              <div className="grid gap-2 sm:grid-cols-2">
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
                        <span className="block text-[0.8125rem] leading-snug text-[var(--text-2)]">
                          {option.description}
                        </span>
                        <span className="mt-1 block font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--signal)]">
                          {option.demoUsername}
                        </span>
                      </span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="form-label" htmlFor="login-username">
                  Username
                </label>
                <input
                  id="login-username"
                  className="form-control"
                  type="text"
                  autoComplete="username"
                  value={loginUsername}
                  onChange={(event) => setLoginUsername(event.target.value)}
                />
              </div>
              <div>
                <label className="form-label" htmlFor="login-password">
                  Password
                </label>
                <input
                  id="login-password"
                  className="form-control"
                  type="password"
                  autoComplete="current-password"
                  value={loginPassword}
                  onChange={(event) => setLoginPassword(event.target.value)}
                />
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

            <button
              className="btn bg-gradient-primary w-100"
              type="submit"
              disabled={isLoggingIn}
            >
              {isLoggingIn ? 'Signing in...' : `Sign in as ${selectedRole.title}`}
            </button>
          </form>
        </section>
      </div>
    </main>
  )
}
