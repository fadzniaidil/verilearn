import { useEffect, useMemo, useState, type FormEvent } from 'react'

import type { StudentFeedbackDetail } from '../api/feedback'
import type {
  ClaimAnalysisRun,
  ParsedDocumentDetail,
  ScoringResult,
  SubmissionDetail,
  VerificationRunResult,
} from '../api/submissions'
import type { AssignedSupervisor } from '../api/students'
import { AssignedSupervisorPanel } from '../components/student/AssignedSupervisorPanel'
import { CurrentSubmissionCard } from '../components/student/CurrentSubmissionCard'
import { HallucinationRiskPanel } from '../components/student/HallucinationRiskPanel'
import { NewSubmissionModal } from '../components/student/NewSubmissionModal'
import { StudentDetailsPanel } from '../components/student/StudentDetailsPanel'
import { StudentFeedbackPanel } from '../components/student/StudentFeedbackPanel'
import { SubmissionsTable } from '../components/student/SubmissionsTable'
import { SubmissionTimeline } from '../components/student/SubmissionTimeline'
import { VersionComparisonPanel } from '../components/VersionComparisonPanel'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { StatTile } from '../components/StatTile'
import { WorkflowSteps } from '../components/WorkflowSteps'
import { SubmissionStatusSummary } from '../components/student/SubmissionStatusSummary'
import { buildSubmissionFlows, railIndex, type SubmissionFlow } from '../lib/submissionFlow'
import type { FormState } from '../types'
import type { ThesisKnowledgeGraph } from '../api/secondBrain'
import { ThesisKnowledgeGraphPanel } from '../components/second-brain/ThesisKnowledgeGraphPanel'
import './student.css'

/**
 * Builds the four-step rail for the selected submission. It repeats the table's
 * rail deliberately: the table answers "which of my theses needs me", this
 * answers "and where exactly is this one", with the round count spelled out so
 * a student and their supervisor read the same number.
 */
function detailSteps(flow: SubmissionFlow) {
  const current = railIndex(flow.stage)
  const labels = [
    {
      label: 'Submitted',
      state: flow.versionCount > 0 ? `Version ${flow.versionCount}` : 'Waiting for file',
    },
    { label: 'AI verification', state: flow.stage === 'analyzing' ? 'Running' : current > 1 ? 'Done' : 'Waiting' },
    {
      label: 'Supervisor review',
      state: flow.stage === 'review' ? 'In queue' : flow.reviewRounds > 0 ? `${flow.reviewRounds} done` : 'Waiting',
    },
    {
      label: 'Revision',
      state:
        flow.stage === 'approved'
          ? 'Not needed'
          : flow.stage === 'revision'
            ? 'Requested'
            : flow.revisionCount > 0
              ? `${flow.revisionCount} made`
              : 'Waiting',
    },
  ]

  return labels.map((step, index) => ({
    ...step,
    complete: index < current,
    active: index === current,
  }))
}

export function StudentPage(props: {
  versionComparison: import('../api/versions').VersionComparison | null
  form: FormState
  setForm: (form: FormState) => void
  submission: SubmissionDetail | null
  studentSubmissions: SubmissionDetail[]
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  latestAnalysis: ParsedDocumentDetail | null
  claimAnalysis: ClaimAnalysisRun | null
  scoringResult: ScoringResult | null
  studentFeedback: StudentFeedbackDetail[]
  assignedSupervisors: AssignedSupervisor[]
  isCreating: boolean
  isUploading: boolean
  isAnalyzing: boolean
  isVerifying: boolean
  isScoring: boolean
  isLoadingFeedback: boolean
  isLoadingAssignedSupervisors: boolean
  isLoadingStudentSubmissions: boolean
  verificationRun: VerificationRunResult | null
  onCreateSubmission: (event: FormEvent<HTMLFormElement>) => Promise<boolean>
  onRunVerification: () => void
  onUpload: () => void
  onAnalyze: () => void
  onRefreshAnalysis: () => void
  onVerifyReferences: () => void
  onAnalyzeClaims: () => void
  onScoreAndRoute: () => void
  onLoadFeedback: () => void
  onLoadAssignedSupervisors: () => void
  onLoadStudentSubmissions: () => void
  onSelectSubmission: (submission: SubmissionDetail) => void
  onOpenMarkdown: (versionId: string) => void
  onConvertMarkdown: (versionId: string) => void
  thesisKnowledgeGraph: ThesisKnowledgeGraph | null
  isLoadingThesisKnowledgeGraph: boolean
  onOpenThesisKnowledgeGraph: () => void
  onCloseThesisKnowledgeGraph: () => void
}) {
  const {
    form,
    setForm,
    submission,
    studentSubmissions,
    selectedFile,
    setSelectedFile,
    latestAnalysis,
    claimAnalysis,
    scoringResult,
    studentFeedback,
    assignedSupervisors,
  } = props

  const [isSubmissionModalOpen, setIsSubmissionModalOpen] = useState(false)
  const [activeDetailTab, setActiveDetailTab] = useState<
    'metadata' | 'versions' | 'analysis' | 'supervisor'
  >('versions')

  const flows = useMemo(
    () => buildSubmissionFlows(studentSubmissions, studentFeedback),
    [studentSubmissions, studentFeedback],
  )
  const selectedFlow = flows.find((flow) => flow.submission.id === submission?.id) ?? null

  /* The check runs on its own after an upload, so nothing the student does will
     bring the result in. Without this the card would sit on "Checking now"
     until they happened to reload, which is indistinguishable from a check that
     never finished.

     Polling stops the moment no version is mid-check, so a settled page makes
     no requests. Five seconds is chosen against a run that takes twenty to
     thirty: frequent enough to feel immediate, rare enough not to hammer the
     API while the model works. */
  const isChecking = studentSubmissions.some((entry) =>
    entry.versions.some(
      (version) =>
        version.verification_state === 'queued' || version.verification_state === 'running',
    ),
  )

  useEffect(() => {
    if (!isChecking) return
    const timer = window.setInterval(() => props.onLoadStudentSubmissions(), 5000)
    return () => window.clearInterval(timer)
    // `props.onLoadStudentSubmissions` is rebuilt every render on the parent, so
    // depending on it would tear down and rebuild the interval each time and
    // effectively never fire.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isChecking])

  const totalRevisions = flows.reduce((sum, flow) => sum + flow.revisionCount, 0)
  const awaitingStudent = flows.filter((flow) => flow.awaitingStudent).length
  const openFlows = flows.filter((flow) => flow.isOpen)
  const inCycle = openFlows.length
  /* Named, not counted: the warning has to be recognisable as *their* thesis,
     or a student will not connect it to the revision they came here to file. */
  const openSubmissionTitles = openFlows.map((flow) => flow.submission.title)

  const canUpload = Boolean(submission && selectedFile && !props.isUploading)
  const canAnalyze = Boolean(submission?.current_version_id && !props.isAnalyzing)
  const canVerify = Boolean(submission && latestAnalysis?.reference_count && !props.isVerifying)
  const canScore = Boolean(submission && latestAnalysis?.reference_count && !props.isScoring)

  async function handleCreateSubmission(event: FormEvent<HTMLFormElement>) {
    const created = await props.onCreateSubmission(event)
    if (created) setIsSubmissionModalOpen(false)
  }

  return (
    <div className="student-workspace">
      <PageHeader
        eyebrow="Student workspace"
        title="Your thesis submissions"
        copy="Track your drafts, review source checks, and turn supervisor feedback into your next revision."
        aside={
          <button
            type="button"
            onClick={() => setIsSubmissionModalOpen(true)}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--ink-800)] bg-[var(--ink-800)] px-4 py-2 font-[family-name:var(--font-ui)] text-[0.875rem] font-semibold text-[var(--text-inverse)] transition-opacity duration-[var(--dur)] hover:opacity-90"
          >
            New submission
          </button>
        }
      />

      <div className="student-stats mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4" aria-label="Submission overview">
        <StatTile
          label="Submissions"
          value={String(flows.length)}
          hint="thesis records"
          empty={flows.length === 0}
        />
        <StatTile
          label="Still in the cycle"
          value={String(inCycle)}
          hint="not yet approved"
          empty={inCycle === 0}
        />
        <StatTile
          label="Revisions submitted"
          value={String(totalRevisions)}
          hint="resubmitted versions"
          empty={totalRevisions === 0}
        />
        <StatTile
          label="Waiting on you"
          value={String(awaitingStudent)}
          hint={awaitingStudent === 0 ? 'nothing to do' : 'needs your action'}
          empty={awaitingStudent === 0}
        />
      </div>

      <div className="student-ledger mb-6">
        <SubmissionsTable
          flows={flows}
          selectedId={submission?.id ?? null}
          isLoading={props.isLoadingStudentSubmissions}
          onSelect={props.onSelectSubmission}
          onNewSubmission={() => setIsSubmissionModalOpen(true)}
          onRefresh={props.onLoadStudentSubmissions}
        />
      </div>

      {!selectedFlow ? (
        <EmptyState
          title="Select a submission to work on it"
          copy="Open a row above to upload a new version, run verification, and read the supervisor's feedback for that thesis."
        />
      ) : (
        <>
          <section className="student-selected mb-6 rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] px-5 py-5 shadow-[var(--shadow-1)]">
            <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
              <div className="min-w-0">
                <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
                  Open submission
                </p>
                <h3 className="mt-1 font-[family-name:var(--font-ui)] text-xl font-semibold tracking-tight text-[var(--text)]">
                  {selectedFlow.submission.title}
                </h3>
              </div>
              <p className="font-[family-name:var(--font-mono)] text-[0.75rem] uppercase tracking-[0.1em] text-[var(--text-2)]">
                Round {selectedFlow.revisionCount + 1} · v
                {Math.max(1, selectedFlow.versionCount)} ·{' '}
                {selectedFlow.reviewRounds} review{selectedFlow.reviewRounds === 1 ? '' : 's'}
              </p>
            </div>
            <WorkflowSteps steps={detailSteps(selectedFlow)} />
          </section>

          <div className="student-detail-grid row g-4">
            <div className="col-lg-8">
              <div className="mb-4">
                <CurrentSubmissionCard
                  flow={selectedFlow}
                  submission={selectedFlow.submission}
                  selectedFile={selectedFile}
                  setSelectedFile={setSelectedFile}
                  latestAnalysis={latestAnalysis}
                  claimAnalysis={claimAnalysis}
                  scoringResult={scoringResult}
                  isUploading={props.isUploading}
                  isAnalyzing={props.isAnalyzing}
                  isVerifying={props.isVerifying}
                  isScoring={props.isScoring}
                  canUpload={canUpload}
                  canAnalyze={canAnalyze}
                  canVerify={canVerify}
                  canScore={canScore}
                  onUpload={props.onUpload}
                  onRunVerification={props.onRunVerification}
                  onAnalyze={props.onAnalyze}
                  onRefreshAnalysis={props.onRefreshAnalysis}
                  onVerifyReferences={props.onVerifyReferences}
                  onAnalyzeClaims={props.onAnalyzeClaims}
                  onScoreAndRoute={props.onScoreAndRoute}
                />
              </div>
              {props.verificationRun && (
                <div className="mb-4">
                  <HallucinationRiskPanel run={props.verificationRun} />
                </div>
              )}
              <SubmissionStatusSummary
                submission={selectedFlow.submission}
                latestAnalysis={latestAnalysis}
                scoringResult={scoringResult}
                feedbackCount={selectedFlow.feedback.length}
              />
              <StudentFeedbackPanel
                feedback={selectedFlow.feedback}
                isLoadingFeedback={props.isLoadingFeedback}
                onLoadFeedback={props.onLoadFeedback}
              />
            </div>
            <div className="col-lg-4">
              <div className="mb-4">
                <SubmissionTimeline flow={selectedFlow} />
              </div>
              {/* Stage 6 of the cycle is "Reflection and Revision", and reflection
                  needs something to reflect on: what this round fixed, and what
                  it did not. */}
              <div className="mb-4">
                <VersionComparisonPanel comparison={props.versionComparison} audience="student" />
              </div>
              <AssignedSupervisorPanel
                assignedSupervisors={assignedSupervisors}
                isLoadingAssignedSupervisors={props.isLoadingAssignedSupervisors}
                onLoadAssignedSupervisors={props.onLoadAssignedSupervisors}
              />
            </div>
            <div className="col-12">
              {selectedFlow.submission.current_version_id && (
                <div className="mb-3 flex justify-end">
                  <button
                    type="button"
                    onClick={props.onOpenThesisKnowledgeGraph}
                    className="mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3.5 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)]"
                  >
                    Open thesis relationship graph
                  </button>
                </div>
              )}
              {(props.thesisKnowledgeGraph || props.isLoadingThesisKnowledgeGraph) && (
                <div className="mb-4">
                  <ThesisKnowledgeGraphPanel
                    graph={props.thesisKnowledgeGraph}
                    isLoading={props.isLoadingThesisKnowledgeGraph}
                    onClose={props.onCloseThesisKnowledgeGraph}
                  />
                </div>
              )}
              <StudentDetailsPanel
                activeTab={activeDetailTab}
                onChangeTab={setActiveDetailTab}
                submission={selectedFlow.submission}
                latestAnalysis={latestAnalysis}
                claimAnalysis={claimAnalysis}
                scoringResult={scoringResult}
                assignedSupervisors={assignedSupervisors}
                onOpenMarkdown={props.onOpenMarkdown}
                onConvertMarkdown={props.onConvertMarkdown}
              />
            </div>
          </div>
        </>
      )}

      <NewSubmissionModal
        open={isSubmissionModalOpen}
        form={form}
        setForm={setForm}
        assignedSupervisors={assignedSupervisors}
        isCreating={props.isCreating}
        openSubmissionTitles={openSubmissionTitles}
        onClose={() => setIsSubmissionModalOpen(false)}
        onSubmit={handleCreateSubmission}
      />
    </div>
  )
}
