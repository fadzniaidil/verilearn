import type { StudentFeedbackDetail } from '../api/feedback'
import type { SubmissionDetail } from '../api/submissions'

/**
 * The student-facing reading of the AI Learning Cycle.
 *
 * Nothing here is stored: a submission's position in the loop is derived from
 * records that already exist — `submissions.status`, the version ledger, and
 * the feedback the supervisor released. Deriving keeps the loop honest. There
 * is no second copy of the truth to drift, and every stage a student sees can
 * be traced back to a row someone actually wrote.
 */

/** The stages a draft moves through. `revision` re-enters `submitted`. */
export type FlowStage =
  | 'draft'
  | 'submitted'
  | 'analyzing'
  | 'review'
  | 'revision'
  | 'approved'
  | 'rejected'

export type FlowTone = 'neutral' | 'active' | 'verify' | 'caution' | 'conflict'

export type StageDefinition = {
  stage: FlowStage
  /** Short label for the rail. */
  label: string
  /** What the student should read into it. */
  meaning: string
  tone: FlowTone
}

/**
 * The four rail positions a live submission cycles through. Terminal states
 * (approved, rejected) are reported separately — they end the rail rather than
 * sitting on it.
 */
export const FLOW_RAIL: FlowStage[] = ['submitted', 'analyzing', 'review', 'revision']

const STAGE_BY_KEY: Record<FlowStage, StageDefinition> = {
  draft: {
    stage: 'draft',
    label: 'Draft',
    meaning: 'Created, waiting for the first file',
    tone: 'neutral',
  },
  submitted: {
    stage: 'submitted',
    label: 'Submitted',
    meaning: 'Version uploaded, ready to analyze',
    tone: 'active',
  },
  analyzing: {
    stage: 'analyzing',
    label: 'Analyzing',
    meaning: 'References and citations being checked',
    tone: 'active',
  },
  review: {
    stage: 'review',
    label: 'Supervisor review',
    meaning: 'With your supervisor for a decision',
    tone: 'caution',
  },
  revision: {
    stage: 'revision',
    label: 'Revision needed',
    meaning: 'Feedback released — revise and resubmit',
    tone: 'caution',
  },
  approved: {
    stage: 'approved',
    label: 'Approved',
    meaning: 'Supervisor accepted this version',
    tone: 'verify',
  },
  rejected: {
    stage: 'rejected',
    label: 'Rejected',
    meaning: 'Not accepted — read the supervisor comments',
    tone: 'conflict',
  },
}

/** Backend `submissions.status` values mapped onto the student-facing stage. */
const STAGE_BY_STATUS: Record<string, FlowStage> = {
  draft: 'draft',
  uploaded: 'submitted',
  analyzing: 'analyzing',
  review_required: 'review',
  revision_required: 'revision',
  approved: 'approved',
  rejected: 'rejected',
}

export function stageDefinition(stage: FlowStage): StageDefinition {
  return STAGE_BY_KEY[stage]
}

export type TimelineEvent = {
  id: string
  at: string
  /** `version` events are the student acting; `feedback` is the supervisor. */
  kind: 'version' | 'feedback'
  actor: 'You' | 'Supervisor'
  title: string
  detail: string
  tone: FlowTone
}

export type SubmissionFlow = {
  submission: SubmissionDetail
  stage: FlowStage
  definition: StageDefinition
  /** Total uploaded versions. Version 1 is the original draft. */
  versionCount: number
  /** Resubmissions after the original — the number a student is asked about. */
  revisionCount: number
  /** Completed supervisor review rounds for this submission. */
  reviewRounds: number
  /** True while the loop is still running. */
  isOpen: boolean
  /** True when the student is the one who has to move next. */
  awaitingStudent: boolean
  lastActivityAt: string
  feedback: StudentFeedbackDetail[]
  latestFeedback: StudentFeedbackDetail | null
  timeline: TimelineEvent[]
  /** One sentence naming the next concrete action, for the table's hint row. */
  nextAction: string
}

const NEXT_ACTION_BY_STAGE: Record<FlowStage, string> = {
  draft: 'Upload your first thesis file',
  submitted: 'Run the analysis on this version',
  analyzing: 'Verify references, then score and route',
  review: 'Nothing to do — waiting on your supervisor',
  revision: 'Revise the flagged items and upload a new version',
  approved: 'No further action needed',
  rejected: 'Read the supervisor comments before resubmitting',
}

export function buildSubmissionFlow(
  submission: SubmissionDetail,
  allFeedback: StudentFeedbackDetail[],
): SubmissionFlow {
  const feedback = allFeedback
    .filter((item) => item.submission_id === submission.id)
    .sort((a, b) => a.created_at.localeCompare(b.created_at))

  const versionCount = submission.versions.length
  const mappedStage = STAGE_BY_STATUS[submission.status] ?? 'submitted'
  // A submission with no file is still a draft whatever the row says.
  const stage: FlowStage = versionCount === 0 && mappedStage !== 'rejected' ? 'draft' : mappedStage

  const timeline: TimelineEvent[] = [
    ...submission.versions.map<TimelineEvent>((version, index) => ({
      id: `version-${version.id}`,
      at: version.uploaded_at,
      kind: 'version',
      actor: 'You',
      title: index === 0 ? 'Submitted version 1' : `Resubmitted as version ${version.version_number}`,
      detail: version.original_filename,
      tone: index === 0 ? 'active' : 'neutral',
    })),
    ...feedback.map<TimelineEvent>((item) => ({
      id: `feedback-${item.id}`,
      at: item.created_at,
      kind: 'feedback',
      actor: 'Supervisor',
      title:
        item.decision_status === 'approved'
          ? 'Approved by supervisor'
          : item.decision_status === 'rejected'
            ? 'Rejected by supervisor'
            : 'Revision requested',
      detail: item.summary,
      tone:
        item.decision_status === 'approved'
          ? 'verify'
          : item.decision_status === 'rejected'
            ? 'conflict'
            : 'caution',
    })),
  ].sort((a, b) => a.at.localeCompare(b.at))

  const isOpen = stage !== 'approved' && stage !== 'rejected'

  return {
    submission,
    stage,
    definition: STAGE_BY_KEY[stage],
    versionCount,
    revisionCount: Math.max(0, versionCount - 1),
    reviewRounds: feedback.length,
    isOpen,
    awaitingStudent: stage !== 'review' && isOpen,
    lastActivityAt: timeline.at(-1)?.at ?? submission.updated_at,
    feedback,
    latestFeedback: feedback.at(-1) ?? null,
    timeline,
    nextAction: NEXT_ACTION_BY_STAGE[stage],
  }
}

export function buildSubmissionFlows(
  submissions: SubmissionDetail[],
  allFeedback: StudentFeedbackDetail[],
): SubmissionFlow[] {
  return submissions
    .map((submission) => buildSubmissionFlow(submission, allFeedback))
    .sort((a, b) => b.lastActivityAt.localeCompare(a.lastActivityAt))
}

/**
 * Position of `stage` on the four-step rail. Terminal stages report the rail as
 * finished so the tracker fills rather than resetting.
 */
export function railIndex(stage: FlowStage): number {
  if (stage === 'draft') return -1
  if (stage === 'approved' || stage === 'rejected') return FLOW_RAIL.length
  return FLOW_RAIL.indexOf(stage)
}

export const TONE_CLASSES: Record<FlowTone, string> = {
  neutral: 'border-[var(--line)] bg-[var(--surface-sunken)] text-[var(--text-2)]',
  active: 'border-[var(--signal-line)] bg-[var(--signal-bg)] text-[var(--signal)]',
  verify: 'border-[var(--verify-line)] bg-[var(--verify-bg)] text-[var(--verify)]',
  caution: 'border-[var(--caution-line)] bg-[var(--caution-bg)] text-[var(--caution)]',
  conflict: 'border-[var(--conflict-line)] bg-[var(--conflict-bg)] text-[var(--conflict)]',
}

export function formatDateTime(value: string): string {
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value
  return parsed.toLocaleString(undefined, {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatRelative(value: string): string {
  const parsed = new Date(value).getTime()
  if (Number.isNaN(parsed)) return value
  const minutes = Math.round((parsed - Date.now()) / 60000)
  const absolute = Math.abs(minutes)
  const formatter = new Intl.RelativeTimeFormat(undefined, { numeric: 'auto' })
  if (absolute < 60) return formatter.format(minutes, 'minute')
  if (absolute < 60 * 24) return formatter.format(Math.round(minutes / 60), 'hour')
  if (absolute < 60 * 24 * 30) return formatter.format(Math.round(minutes / (60 * 24)), 'day')
  return formatter.format(Math.round(minutes / (60 * 24 * 30)), 'month')
}
