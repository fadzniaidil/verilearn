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
  const latestVersion = submission?.versions.at(-1) ?? null
  const hasDraft = Boolean(submission?.current_version_id && latestVersion)
  const verificationState = latestVersion?.verification_state ?? 'not_started'
  const references = latestAnalysis?.references ?? []
  const hasReferenceResults =
    references.length > 0 && references.every((reference) => reference.latest_verification !== null)
  const unresolvedReferences = references.filter(
    (reference) => reference.latest_verification?.status !== 'verified',
  )
  const fallbackEvidenceComplete =
    unresolvedReferences.length > 0 &&
    unresolvedReferences.every((reference) => reference.plausibility_assessment !== null)

  /* This tracker is deliberately derived from persisted work rather than a
     generic "workflow complete" flag. In particular, parsing a draft is not
     proof that Crossref verification, fallback evidence assessment, or routing
     completed. */
  const stages: WorkflowStep[] = [
    { label: 'Submission', state: hasDraft ? 'Draft uploaded' : 'Next', complete: hasDraft, active: !hasDraft },
    {
      label: 'AI verification',
      state:
        !hasDraft ? 'Waiting' :
        verificationState === 'complete' ? 'Complete' :
        verificationState === 'running' ? 'Running' :
        verificationState === 'queued' ? 'Queued' :
        verificationState === 'failed' ? 'Needs review' : 'Next',
      complete: verificationState === 'complete',
      active: hasDraft && verificationState !== 'complete',
    },
    {
      label: 'Reference crawl',
      state:
        verificationState !== 'complete' ? 'Waiting' :
        references.length === 0 ? 'Needs review' :
        !hasReferenceResults ? 'Crossref pending' :
        unresolvedReferences.length === 0 ? 'Crossref complete' :
        fallbackEvidenceComplete ? 'Fallback checked' : 'Evidence needed',
      complete:
        verificationState === 'complete' &&
        hasReferenceResults &&
        (unresolvedReferences.length === 0 || fallbackEvidenceComplete),
      active:
        verificationState === 'complete' &&
        (references.length === 0 ||
          !hasReferenceResults ||
          (unresolvedReferences.length > 0 && !fallbackEvidenceComplete)),
    },
    {
      label: 'Risk routing',
      state: hasScore ? 'Complete' : verificationState === 'complete' && hasReferenceResults ? 'Next' : 'Waiting',
      complete: hasScore,
      active: !hasScore && verificationState === 'complete' && hasReferenceResults &&
        (unresolvedReferences.length === 0 || fallbackEvidenceComplete),
    },
    { label: 'Supervisor review', state: hasScore ? 'Waiting' : 'Waiting', complete: false, active: false },
    { label: 'Reflection', state: 'Waiting', complete: false, active: false },
  ]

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
      : !hasDraft
        ? {
            title: 'Upload the first draft',
            copy: 'The submission record exists, but it has no thesis version yet. Uploading a draft starts the verification cycle.',
          }
        : verificationState === 'queued' || verificationState === 'running'
          ? {
              title: 'AI verification is running',
              copy: 'The draft is being parsed and checked. The reference crawl will report its own Crossref and fallback-evidence status when this run completes.',
            }
          : verificationState === 'failed'
            ? {
                title: 'Verification needs supervisor review',
                copy: latestVersion?.verification_error ?? 'The automated run did not complete, so this draft must be reviewed by a person.',
              }
          : !hasAnalysis
            ? {
                title: 'Review the verification result',
                copy: 'The draft has completed its run, but analysis evidence is not loaded in this workspace yet.',
              }
            : !hasReferenceResults
              ? {
                  title: 'Complete the reference crawl',
                  copy: 'The draft was parsed, but Crossref evidence is incomplete. Run the reference check before scoring or routing.',
                }
              : unresolvedReferences.length > 0 && !fallbackEvidenceComplete
                ? {
                    title: 'Gather supporting evidence',
                    copy: 'Some sources are not confirmed by Crossref. Their fallback evidence must be assessed and shown to a supervisor before the case is settled.',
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
        eyebrow={`${roleLabels[role]} overview`}
        title={`Welcome back, ${session.user.name.split(' ')[0]}`}
        copy={reviews ? 'Your review work, evidence, and next steps in one place.' : 'Every revision is a step forward. Here’s where your research stands.'}
        aside={
          <span className={`role-mark ${roleOption.accent}`}>{roleOption.initials}</span>
        }
      />

      <div className="mb-6 grid gap-4 lg:grid-cols-3">
        {/* The next move gets the emphatic treatment — it is the only thing on
            this screen the reader can act on. */}
        <section className="dashboard-next text-[var(--text-inverse)] lg:col-span-2">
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

      <section className="dashboard-progress mb-6">
        <h3 className="mb-2 text-sm font-semibold text-[var(--text)]">Your learning cycle</h3>
        <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]">
          {submission ? `Progress for “${submission.title}”.` : 'Upload a draft to start your first verification cycle.'}
        </p>
        <WorkflowSteps steps={stages} />
      </section>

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
