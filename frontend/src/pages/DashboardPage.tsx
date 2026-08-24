import type { AuthSession } from '../api/auth'
import type { ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../api/submissions'
import { getRoleOption, roleLabels } from '../constants/roles'
import { formatPermission } from '../lib/format'
import { PageHeader } from '../components/PageHeader'
import { StatTile } from '../components/StatTile'
import { WorkflowSteps, type WorkflowStep } from '../components/WorkflowSteps'

/** Roles whose job is to act on routed cases, so review pressure is their signal. */
const reviewingRoles = ['supervisor', 'examiner', 'admin', 'programme_coordinator']

export function DashboardPage({
  session,
  submission,
  latestAnalysis,
  scoringResult,
  queueStats,
  onOpenWorkspace,
  workspaceLabel,
}: {
  session: AuthSession
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  queueStats: { pending: number; high: number; medium: number }
  onOpenWorkspace?: () => void
  workspaceLabel?: string
}) {
  const role = session.user.role
  const roleOption = getRoleOption(role)
  const reviews = reviewingRoles.includes(role)

  const hasSubmission = Boolean(submission)
  const hasAnalysis = Boolean(latestAnalysis)
  const hasScore = Boolean(scoringResult)

  /* The six stages of the cycle, resolved against what this account has done.
     Stage 06 re-enters stage 01: a revision is a new version, never an
     overwrite, so the loop never reports itself "finished". */
  const stageDone = [hasSubmission, hasAnalysis, hasAnalysis, hasScore, false, false]
  const currentStage = stageDone.indexOf(false)
  const stages: WorkflowStep[] = [
    'Submission',
    'AI verification',
    'Reference crawl',
    'Risk routing',
    'Supervisor review',
    'Reflection',
  ].map((label, index) => ({
    label,
    state: stageDone[index] ? 'Done' : index === currentStage ? 'Next' : 'Waiting',
    complete: stageDone[index],
    active: index === currentStage,
  }))

  /* One sentence naming the single next move, in the vocabulary of the person
     reading it rather than the system's. */
  const nextMove = reviews
    ? queueStats.pending > 0
      ? {
          title: `${queueStats.pending} case${queueStats.pending === 1 ? '' : 's'} waiting on you`,
          copy:
            queueStats.high > 0
              ? `${queueStats.high} of them are high risk and are prioritised at the top of the queue.`
              : 'Open the queue to inspect evidence and record decisions.',
        }
      : {
          title: 'Nothing routed to you right now',
          copy:
            'Cases arrive here when verification returns an uncertain, conflicting, or risky result. Nothing needs your judgement yet.',
        }
    : !hasSubmission
      ? {
          title: 'Start a submission',
          copy: 'Enter your thesis details to open a versioned record. Nothing is analysed until you upload a draft.',
        }
      : !hasAnalysis
        ? {
            title: 'Upload a draft and run the checks',
            copy: 'Your submission exists but no draft has been analysed yet. Citations and references are read from the uploaded file.',
          }
        : !hasScore
          ? {
              title: 'Score the verified references',
              copy: 'References have been checked. Scoring turns those results into a rubric total and a risk band.',
            }
          : {
              title: 'Waiting on supervisor review',
              copy: 'Your draft has been scored and routed. Feedback appears here once a supervisor records a decision.',
            }

  return (
    <>
      <PageHeader
        eyebrow="Role dashboard"
        title={roleLabels[role]}
        copy="AI checks support routing. Uncertain and risky academic cases stay with human reviewers."
        aside={
          <span className={`role-mark ${roleOption.accent}`}>{roleOption.initials}</span>
        }
      />

      <section className="mb-6">
        <h3 className="mb-3 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
          Where the work is
        </h3>
        <WorkflowSteps steps={stages} />
      </section>

      <div className="mb-6 grid gap-4 lg:grid-cols-3">
        {/* The next move gets the emphatic treatment — it is the only thing on
            this screen the reader can act on. */}
        <section className="rounded-[var(--r-lg)] bg-[var(--ink-900)] p-6 text-[var(--text-inverse)] lg:col-span-2">
          <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-white/45">
            Next
          </p>
          <h3 className="mt-2 font-[family-name:var(--font-ui)] text-xl font-semibold text-white">
            {nextMove.title}
          </h3>
          <p className="mt-2 max-w-[56ch] text-[0.9375rem] leading-relaxed text-white/70">
            {nextMove.copy}
          </p>
          {onOpenWorkspace && workspaceLabel && (
            <button
              type="button"
              onClick={onOpenWorkspace}
              className="mt-5 rounded-[var(--r-sm)] bg-white px-4 py-2 text-[0.9375rem] font-semibold text-[var(--ink-900)] transition-colors duration-150 hover:bg-white/85 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Open {workspaceLabel}
            </button>
          )}
        </section>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-1">
          {reviews ? (
            <>
              <StatTile
                label="Waiting on you"
                value={String(queueStats.pending)}
                hint={queueStats.pending === 1 ? 'case' : 'cases'}
                empty={queueStats.pending === 0}
              />
              <StatTile
                label="High risk"
                value={String(queueStats.high)}
                hint="prioritised first"
                empty={queueStats.high === 0}
              />
            </>
          ) : (
            <>
              <StatTile
                label="Current submission"
                value={submission?.status ?? 'Not started'}
                empty={!hasSubmission}
              />
              <StatTile
                label="Rubric score"
                value={scoringResult ? String(scoringResult.rubric_score.total_score) : 'Not scored'}
                hint={scoringResult ? 'out of 20' : undefined}
                empty={!hasScore}
              />
            </>
          )}
        </div>
      </div>

      {/* Permissions are reference material, not work: available when asked
          for, never occupying the screen someone opens to get something done. */}
      <details className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] px-5 py-4">
        <summary className="cursor-pointer font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
          What this role can do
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
    </>
  )
}
