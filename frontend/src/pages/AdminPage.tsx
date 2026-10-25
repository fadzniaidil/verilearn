import type { AuthSession } from '../api/auth'
import { PageHeader } from '../components/PageHeader'
import { formatPermission } from '../lib/format'
import { AISettingsPanel } from '../components/admin/AISettingsPanel'
import { SecondBrainVaultPanel } from '../components/admin/SecondBrainVaultPanel'
import { SupervisionPanel } from '../components/admin/SupervisionPanel'

export function AdminPage({ session }: { session: AuthSession }) {
  const matrix = [
    ['Student', 'Submission upload, analysis run, feedback view'],
    ['Supervisor', 'Queue review, expert decisions, supervisor dashboard'],
    ['Admin', 'Role and permission governance, settings, audit views'],
    ['Examiner', 'Read-only evidence inspection and rubric review'],
    ['Programme Coordinator', 'Programme reports and workload visibility'],
  ]

  return (
    <>
      <PageHeader
        eyebrow="Admin workspace"
        title="Govern access and auditability"
        copy="Manage role boundaries, assign students to supervisors, and keep supervision accountable before submissions begin."
      />
      <div className="mb-6 grid gap-5 lg:grid-cols-12">
        {/* Supervision is the gate on the whole cycle — a student cannot submit
            until they have a main supervisor — so it leads the screen. */}
        <div className="lg:col-span-5">
          <SupervisionPanel actorUsername={session.user.username} />
        </div>

        <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)] lg:col-span-7">
          <h2 className="mb-4 font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
            What each role can reach
          </h2>
          <dl className="divide-y divide-[var(--line)] border-t border-[var(--line)]">
            {matrix.map(([role, access]) => (
              <div key={role} className="grid gap-1 py-3 sm:grid-cols-[10rem_1fr] sm:gap-4">
                <dt className="font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                  {role}
                </dt>
                <dd className="text-[0.875rem] text-[var(--text-2)]">{access}</dd>
              </div>
            ))}
          </dl>

          <details className="mt-5 border-t border-[var(--line)] pt-4">
            <summary className="cursor-pointer text-[0.875rem] font-semibold text-[var(--text)]">
              Your own session ({session.user.email})
            </summary>
            <ul className="mt-3 flex flex-wrap gap-2">
              {session.permissions.map((permission) => (
                <li
                  key={permission}
                  className="rounded-[var(--r-pill)] bg-[var(--signal-bg)] px-3 py-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.08em] text-[var(--signal)]"
                >
                  {formatPermission(permission)}
                </li>
              ))}
            </ul>
          </details>
        </section>
      </div>

      <div className="mb-6">
        <AISettingsPanel />
      </div>

      <div className="card mt-4">
        <div className="card-header card-heading">
          <h2 className="h5 mb-1">Second Brain</h2>
          <p className="text-sm text-secondary mb-0">
            The research vault is read from <code>SECOND_BRAIN_VAULT_DIR</code>. Ingestion,
            synthesis, and auditing belong to that vault&rsquo;s own tooling, so there is
            nothing to promote or curate here.
          </p>
        </div>
        <div className="card-body">
          <SecondBrainVaultPanel />
        </div>
      </div>
    </>
  )
}
