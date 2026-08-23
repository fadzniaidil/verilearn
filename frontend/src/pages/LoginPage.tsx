import type { FormEvent } from 'react'

import type { UserRole } from '../api/auth'
import { getRoleOption, roleOptions } from '../constants/roles'
import { statusClasses } from '../constants/status'
import type { ApiState } from '../types'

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
    <main className="auth-page">
      <section className="container auth-container">
        <div className="row min-vh-100 align-items-center justify-content-center">
          <div className="col-xl-11">
            <div className="row g-4 align-items-stretch auth-grid">
              <div className="col-lg-4">
                <div className="auth-story h-100">
                  <span className={statusClasses[apiState.status]}>
                    {apiState.status === 'checking' && 'Checking API'}
                    {apiState.status === 'connected' &&
                      `API connected: ${apiState.data.service}`}
                    {apiState.status === 'offline' && 'API offline'}
                  </span>
                  <div>
                    <p className="text-xs text-uppercase font-weight-bold text-white-50 mb-2">
                      AI Learning Cycle
                    </p>
                    <h1 className="auth-title">VERILEARN</h1>
                    <p className="auth-copy">
                      Submit, verify, review, and revise — a six-stage loop
                      that keeps students, supervisors, reviewers, and programme
                      administrators on the same evidence.
                    </p>
                  </div>
                  <div className="auth-principle">
                    <p className="text-xs text-uppercase font-weight-bold text-white-50 mb-2">
                      Academic safety rule
                    </p>
                    <p className="mb-0">
                      Uncertain, medium-risk, high-risk, and conflicting cases
                      stay routed to human review.
                    </p>
                  </div>
                </div>
              </div>
              <div className="col-lg-5">
                <div className="card auth-card h-100">
                  <div className="card-body p-4 p-lg-5">
                    <div className="d-flex align-items-center gap-3 mb-4">
                      <span className={`role-mark ${selectedRole.accent}`}>
                        {selectedRole.initials}
                      </span>
                      <div>
                        <p className="text-xs text-uppercase font-weight-bold text-secondary mb-1">
                          Sign in as
                        </p>
                        <h2 className="h4 mb-0">{selectedRole.title}</h2>
                      </div>
                    </div>
                    <p className="text-sm text-secondary mb-4">
                      Choose a role to open its dashboard and permissions. This
                      MVP login is for workflow testing while production identity
                      is still being designed.
                    </p>
                    <form onSubmit={onLogin}>
                      <label className="form-label" htmlFor="login-role">
                        Role
                      </label>
                      <select
                        id="login-role"
                        className="form-select mb-3"
                        value={loginRole}
                        onChange={(event) =>
                          setLoginRole(event.target.value as UserRole)
                        }
                      >
                        {roleOptions.map((option) => (
                          <option key={option.role} value={option.role}>
                            {option.title}
                          </option>
                        ))}
                      </select>
                      <label className="form-label" htmlFor="login-username">
                        Username
                      </label>
                      <input
                        id="login-username"
                        className="form-control"
                        type="text"
                        value={loginUsername}
                        onChange={(event) => setLoginUsername(event.target.value)}
                      />
                      <label className="form-label mt-3" htmlFor="login-password">
                        Password
                      </label>
                      <input
                        id="login-password"
                        className="form-control"
                        type="password"
                        value={loginPassword}
                        onChange={(event) => setLoginPassword(event.target.value)}
                      />
                      {message && (
                        <div className="alert alert-warning mt-3 py-2" role="alert">
                          {message}
                        </div>
                      )}
                      <button
                        className="btn bg-gradient-primary w-100 mt-4"
                        type="submit"
                        disabled={isLoggingIn}
                      >
                        {isLoggingIn ? 'Signing in...' : 'Sign in'}
                      </button>
                    </form>
                  </div>
                </div>
              </div>
              <div className="col-lg-3">
                <div className="role-stack h-100">
                  {roleOptions.map((option) => (
                    <button
                      type="button"
                      className={`role-card text-start ${
                        loginRole === option.role ? 'role-card-active' : ''
                      }`}
                      onClick={() => {
                        setLoginRole(option.role)
                        setLoginUsername(option.demoUsername)
                        setLoginPassword(option.demoPassword)
                      }}
                      key={option.role}
                    >
                      <span className={`role-mark role-mark-sm ${option.accent}`}>
                        {option.initials}
                      </span>
                      <span>
                        <strong>{option.title}</strong>
                        <small>{option.description}</small>
                        <small className="text-primary">{option.demoUsername}</small>
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  )
}
