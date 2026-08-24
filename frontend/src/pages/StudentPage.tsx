import { useState, type FormEvent } from 'react'

import type { StudentFeedbackDetail } from '../api/feedback'
import type { ClaimAnalysisRun, ParsedDocumentDetail, ScoringResult, SubmissionDetail } from '../api/submissions'
import type { AssignedSupervisor } from '../api/students'
import { AssignedSupervisorPanel } from '../components/student/AssignedSupervisorPanel'
import { CurrentSubmissionCard } from '../components/student/CurrentSubmissionCard'
import { StudentDetailsPanel } from '../components/student/StudentDetailsPanel'
import { StudentFeedbackPanel } from '../components/student/StudentFeedbackPanel'
import { StudentSubmissionList } from '../components/student/StudentSubmissionList'
import { PageHeader } from '../components/PageHeader'
import { WorkflowSteps } from '../components/WorkflowSteps'
import { SubmissionStatusSummary } from '../components/student/SubmissionStatusSummary'
import type { FormState } from '../types'
import type { ThesisKnowledgeGraph } from '../api/secondBrain'
import { ThesisKnowledgeGraphPanel } from '../components/second-brain/ThesisKnowledgeGraphPanel'

export function StudentPage(props: {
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
  onCreateSubmission: (event: FormEvent<HTMLFormElement>) => void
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
  const canUpload = Boolean(submission && selectedFile && !props.isUploading)
  const canAnalyze = Boolean(submission?.current_version_id && !props.isAnalyzing)
  const canVerify = Boolean(submission && latestAnalysis?.reference_count && !props.isVerifying)
  const canScore = Boolean(submission && latestAnalysis?.reference_count && !props.isScoring)
  const [activeDetailTab, setActiveDetailTab] = useState<
    'metadata' | 'versions' | 'analysis' | 'supervisor'
  >('versions')
  const latestVersion = submission?.versions.at(-1) ?? null
  const hasFeedback = studentFeedback.length > 0
  const workflowSteps = [
    {
      label: 'Submission',
      state: submission ? 'Complete' : 'Next',
      complete: Boolean(submission),
      active: !submission,
    },
    {
      label: 'Upload',
      state: latestVersion
        ? `Version ${latestVersion.version_number}`
        : submission
          ? 'Next'
          : 'Waiting',
      complete: Boolean(latestVersion),
      active: Boolean(submission && !latestVersion),
    },
    {
      label: 'Analyze',
      state: latestAnalysis ? 'Complete' : latestVersion ? 'Next' : 'Waiting',
      complete: Boolean(latestAnalysis),
      active: Boolean(latestVersion && !latestAnalysis),
    },
    {
      label: 'Feedback',
      state: hasFeedback ? 'Available' : scoringResult ? 'Ready to check' : 'Waiting',
      complete: hasFeedback,
      active: Boolean(scoringResult && !hasFeedback),
    },
  ]

  return (
    <>
      <PageHeader
        eyebrow="Student workspace"
        title="Submit and verify thesis drafts"
        copy="Create versioned submissions, upload draft files, run reference checks, and read feedback after supervisor review."
      />
      <div className="mb-6">
        <WorkflowSteps steps={workflowSteps} />
      </div>
      <div className="row g-4">
        <div className="col-lg-8">
          <CurrentSubmissionCard
            form={form}
            setForm={setForm}
            submission={submission}
            selectedFile={selectedFile}
            setSelectedFile={setSelectedFile}
            latestAnalysis={latestAnalysis}
            claimAnalysis={claimAnalysis}
            scoringResult={scoringResult}
            isCreating={props.isCreating}
            isUploading={props.isUploading}
            isAnalyzing={props.isAnalyzing}
            isVerifying={props.isVerifying}
            isScoring={props.isScoring}
            canUpload={canUpload}
            canAnalyze={canAnalyze}
            canVerify={canVerify}
            canScore={canScore}
            onCreateSubmission={props.onCreateSubmission}
            onUpload={props.onUpload}
            onAnalyze={props.onAnalyze}
            onRefreshAnalysis={props.onRefreshAnalysis}
            onVerifyReferences={props.onVerifyReferences}
            onAnalyzeClaims={props.onAnalyzeClaims}
            onScoreAndRoute={props.onScoreAndRoute}
          />
          <SubmissionStatusSummary
            submission={submission}
            latestAnalysis={latestAnalysis}
            scoringResult={scoringResult}
            feedbackCount={studentFeedback.length}
          />
          <StudentFeedbackPanel
            feedback={studentFeedback}
            isLoadingFeedback={props.isLoadingFeedback}
            onLoadFeedback={props.onLoadFeedback}
          />
        </div>
        <div className="col-lg-4">
          <StudentSubmissionList
            submission={submission}
            studentSubmissions={studentSubmissions}
            isLoadingStudentSubmissions={props.isLoadingStudentSubmissions}
            onLoadStudentSubmissions={props.onLoadStudentSubmissions}
            onSelectSubmission={props.onSelectSubmission}
          />
          <AssignedSupervisorPanel
            assignedSupervisors={assignedSupervisors}
            isLoadingAssignedSupervisors={props.isLoadingAssignedSupervisors}
            onLoadAssignedSupervisors={props.onLoadAssignedSupervisors}
          />
        </div>
        <div className="col-12">
          {submission?.current_version_id && (
            <div className="d-flex justify-content-end mb-3">
              <button className="btn btn-outline-dark mb-0" type="button" onClick={props.onOpenThesisKnowledgeGraph}>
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
            submission={submission}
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
  )
}
