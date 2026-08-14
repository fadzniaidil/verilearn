import { useCallback, useMemo, useState, type FormEvent } from 'react'

import { assignStudentToSupervisor } from './api/admin'
import { login, type AuthSession, type UserRole } from './api/auth'
import { fetchStudentFeedback, type StudentFeedbackDetail } from './api/feedback'
import {
  fetchReviewQueue,
  fetchReviewQueueDetail,
  submitExpertDecision,
  type ExpertDecisionPayload,
  type ReviewQueueDetail,
  type ReviewQueueSummary,
} from './api/review'
import {
  analyzeSubmission,
  convertThesisVersionMarkdown,
  createSubmission,
  fetchSubmissionAnalysis,
  fetchThesisVersionMarkdown,
  scoreSubmission,
  type ParsedDocumentDetail,
  type ScoringResult,
  type SubmissionDetail,
  uploadThesisVersion,
  verifySubmissionReferences,
} from './api/submissions'
import {
  fetchAssignedSupervisors,
  fetchStudentSubmissions,
  type AssignedSupervisor,
} from './api/students'
import {
  fetchSupervisorDashboard,
  fetchSupervisorSubmissions,
  type SupervisorDashboard,
} from './api/supervisors'
import { getRoleOption, roleLabels } from './constants/roles'
import { statusClasses } from './constants/status'
import { useHealthCheck } from './hooks/useHealthCheck'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'
import { StudentPage } from './pages/StudentPage'
import { SupervisorPage } from './pages/SupervisorPage'
import { AdminPage } from './pages/AdminPage'
import { ExaminerPage } from './pages/ExaminerPage'
import { CoordinatorPage } from './pages/CoordinatorPage'
import {
  initialAssignmentForm,
  initialDecisionForm,
  initialForm,
  type AssignmentFormState,
  type DecisionFormState,
  type FormState,
  type PageKey,
} from './types'

function App() {
  const [session, setSession] = useState<AuthSession | null>(null)
  const [activePage, setActivePage] = useState<PageKey>('dashboard')
  const apiState = useHealthCheck()
  const [loginRole, setLoginRole] = useState<UserRole>('student')
  const [loginUsername, setLoginUsername] = useState('student')
  const [loginPassword, setLoginPassword] = useState('Student@123')
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  const [form, setForm] = useState<FormState>(initialForm)
  const [submission, setSubmission] = useState<SubmissionDetail | null>(null)
  const [studentSubmissions, setStudentSubmissions] = useState<SubmissionDetail[]>([])
  const [supervisorSubmissions, setSupervisorSubmissions] = useState<SubmissionDetail[]>([])
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [latestAnalysis, setLatestAnalysis] = useState<ParsedDocumentDetail | null>(null)
  const [scoringResult, setScoringResult] = useState<ScoringResult | null>(null)
  const [reviewQueue, setReviewQueue] = useState<ReviewQueueSummary[]>([])
  const [reviewDetail, setReviewDetail] = useState<ReviewQueueDetail | null>(null)
  const [studentFeedback, setStudentFeedback] = useState<StudentFeedbackDetail[]>([])
  const [assignedSupervisors, setAssignedSupervisors] = useState<AssignedSupervisor[]>([])
  const [supervisorDashboard, setSupervisorDashboard] = useState<SupervisorDashboard | null>(
    null,
  )
  const [dashboardSupervisorId, setDashboardSupervisorId] = useState('')
  const [decisionForm, setDecisionForm] = useState<DecisionFormState>(initialDecisionForm)
  const [assignmentForm, setAssignmentForm] = useState<AssignmentFormState>(
    initialAssignmentForm,
  )
  const [isCreating, setIsCreating] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [isVerifying, setIsVerifying] = useState(false)
  const [isScoring, setIsScoring] = useState(false)
  const [isLoadingQueue, setIsLoadingQueue] = useState(false)
  const [isSubmittingDecision, setIsSubmittingDecision] = useState(false)
  const [isLoadingFeedback, setIsLoadingFeedback] = useState(false)
  const [isLoadingAssignedSupervisors, setIsLoadingAssignedSupervisors] = useState(false)
  const [isLoadingStudentSubmissions, setIsLoadingStudentSubmissions] = useState(false)
  const [isLoadingSupervisorSubmissions, setIsLoadingSupervisorSubmissions] = useState(false)
  const [isLoadingDashboard, setIsLoadingDashboard] = useState(false)
  const [isAssigningSupervisor, setIsAssigningSupervisor] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [markdownPreview, setMarkdownPreview] = useState<{
    title: string
    content: string
  } | null>(null)

  const permissions = useMemo(() => new Set(session?.permissions ?? []), [session])
  const can = useCallback((permission: string) => permissions.has(permission), [permissions])

  const navItems = useMemo(() => {
    const items: Array<{ key: PageKey; label: string; permission: string }> = [
      { key: 'dashboard', label: 'Dashboard', permission: 'dashboard:view' },
      { key: 'student', label: 'Student Page', permission: 'submission:create' },
      { key: 'supervisor', label: 'Supervisor Page', permission: 'review_queue:view' },
      { key: 'admin', label: 'Admin Page', permission: 'users:manage' },
      { key: 'examiner', label: 'Examiner Page', permission: 'rubric:view' },
      { key: 'coordinator', label: 'Coordinator Page', permission: 'reports:view' },
    ]
    return items.filter((item) => can(item.permission))
  }, [can])

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsLoggingIn(true)
    setMessage(null)
    try {
      const authSession = await login(loginUsername, loginPassword)
      setSession(authSession)
      setActivePage((authSession.landing_page as PageKey) || 'dashboard')
      setForm((current) => ({
        ...current,
        student_name:
          authSession.user.role === 'student' ? authSession.user.name : current.student_name,
        student_email:
          authSession.user.role === 'student'
            ? authSession.user.email
            : current.student_email,
        supervisor_name:
          authSession.user.role === 'supervisor'
            ? authSession.user.name
            : current.supervisor_name,
        supervisor_email:
          authSession.user.role === 'supervisor'
            ? authSession.user.email
            : current.supervisor_email,
      }))
      if (authSession.user.role === 'student') {
        await handleLoadAssignedSupervisors(authSession.user.id)
        await handleLoadStudentSubmissions(authSession.user.id)
      }
      if (authSession.user.role === 'supervisor') {
        await handleLoadSupervisorSubmissions(authSession.user.id)
        await handleRefreshQueue()
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Login failed')
    } finally {
      setIsLoggingIn(false)
    }
  }

  async function handleCreateSubmission(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsCreating(true)
    setMessage(null)
    try {
      const created = await createSubmission({
        ...form,
        programme: form.programme || undefined,
        supervisor_name: form.supervisor_name || undefined,
        supervisor_email: form.supervisor_email || undefined,
      })
      setSubmission(created)
      setStudentSubmissions((current) => [created, ...current])
      setLatestAnalysis(null)
      setScoringResult(null)
      setStudentFeedback([])
      setDashboardSupervisorId(created.supervisor_id ?? '')
      setMessage('Submission created. Upload a thesis draft to create version 1.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Submission failed')
    } finally {
      setIsCreating(false)
    }
  }

  async function handleUpload() {
    if (!submission || !selectedFile) return
    setIsUploading(true)
    setMessage(null)
    try {
      const updated = await uploadThesisVersion(submission.id, selectedFile)
      setSubmission(updated)
      setStudentSubmissions((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      )
      setLatestAnalysis(null)
      setScoringResult(null)
      setSelectedFile(null)
      setMessage('Thesis version uploaded successfully.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Upload failed')
    } finally {
      setIsUploading(false)
    }
  }

  async function handleAnalyze() {
    if (!submission) return
    setIsAnalyzing(true)
    setMessage('Analysis running. DOCX citation parsing is in progress.')
    try {
      const analysis = await analyzeSubmission(submission.id)
      setLatestAnalysis(analysis)
      setScoringResult(null)
      setMessage(
        `Analysis complete: ${analysis.citation_count} citations and ${analysis.reference_count} references extracted.`,
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Analysis failed')
    } finally {
      setIsAnalyzing(false)
    }
  }

  async function handleRefreshAnalysis() {
    if (!submission) return
    try {
      const analysis = await fetchSubmissionAnalysis(submission.id)
      setLatestAnalysis(analysis.analyses[0] ?? null)
      setMessage(
        analysis.analyses.length > 0
          ? 'Latest analysis loaded.'
          : 'No analysis has been recorded for this submission yet.',
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Analysis refresh failed')
    }
  }

  async function handleVerifyReferences() {
    if (!submission) return
    setIsVerifying(true)
    setMessage('Crossref verification running for extracted references.')
    try {
      const batch = await verifySubmissionReferences(submission.id)
      const refreshed = await fetchSubmissionAnalysis(submission.id)
      setLatestAnalysis(refreshed.analyses[0] ?? latestAnalysis)
      setScoringResult(null)
      setMessage(
        `Reference verification complete: ${batch.verifications.length} references checked.`,
      )
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Reference verification failed',
      )
    } finally {
      setIsVerifying(false)
    }
  }

  async function handleScoreAndRoute() {
    if (!submission) return
    setIsScoring(true)
    setMessage('Rubric scoring and risk routing running.')
    try {
      const result = await scoreSubmission(submission.id)
      setScoringResult(result)
      setSubmission({
        ...submission,
        status:
          result.risk_assessment.routing_decision === 'auto_approved'
            ? 'approved'
            : 'review_required',
      })
      setMessage(
        `Routing complete: ${result.risk_assessment.risk_level} risk, ${result.risk_assessment.routing_decision.replaceAll('_', ' ')}.`,
      )
      if (result.review_queue_item) await handleRefreshQueue()
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Scoring failed')
    } finally {
      setIsScoring(false)
    }
  }

  async function handleRefreshQueue() {
    setIsLoadingQueue(true)
    try {
      const items = await fetchReviewQueue()
      setReviewQueue(items)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Queue refresh failed')
    } finally {
      setIsLoadingQueue(false)
    }
  }

  async function handleOpenReview(itemId: string) {
    setMessage(null)
    try {
      const detail = await fetchReviewQueueDetail(itemId)
      setReviewDetail(detail)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Review detail failed')
    }
  }

  async function handleSubmitDecision(decisionType: ExpertDecisionPayload['decision_type']) {
    if (!reviewDetail) return
    setIsSubmittingDecision(true)
    setMessage(null)
    try {
      const decision = await submitExpertDecision(reviewDetail.item.id, {
        decision_type: decisionType,
        comments: decisionForm.comments || undefined,
        supervisor_name: decisionForm.supervisor_name || session?.user.name,
        supervisor_email: decisionForm.supervisor_email || session?.user.email,
      })
      const refreshed = await fetchReviewQueueDetail(reviewDetail.item.id)
      setReviewDetail(refreshed)
      setDecisionForm(initialDecisionForm)
      await handleRefreshQueue()
      setMessage(`Decision recorded: ${decision.decision_type.replaceAll('_', ' ')}.`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Decision failed')
    } finally {
      setIsSubmittingDecision(false)
    }
  }

  async function handleLoadFeedback() {
    if (!submission?.student_id) {
      setMessage('Create or load a student submission before requesting feedback.')
      return
    }
    setIsLoadingFeedback(true)
    try {
      const feedback = await fetchStudentFeedback(submission.student_id)
      setStudentFeedback(feedback)
      setMessage(
        feedback.length > 0
          ? 'Student feedback loaded.'
          : 'No feedback has been recorded for this student yet.',
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Feedback load failed')
    } finally {
      setIsLoadingFeedback(false)
    }
  }

  async function handleLoadAssignedSupervisors(studentId = session?.user.id) {
    if (!studentId) {
      return
    }
    setIsLoadingAssignedSupervisors(true)
    try {
      const supervisors = await fetchAssignedSupervisors(studentId)
      setAssignedSupervisors(supervisors)
      const primarySupervisor = supervisors[0]
      if (primarySupervisor) {
        setForm((current) => ({
          ...current,
          supervisor_name: primarySupervisor.supervisor_name,
          supervisor_email: primarySupervisor.supervisor_email,
        }))
      }
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Assigned supervisor load failed',
      )
    } finally {
      setIsLoadingAssignedSupervisors(false)
    }
  }

  async function handleLoadStudentSubmissions(studentId = session?.user.id) {
    if (!studentId) {
      return
    }
    setIsLoadingStudentSubmissions(true)
    try {
      const items = await fetchStudentSubmissions(studentId)
      setStudentSubmissions(items)
      setSubmission((current) => current ?? items[0] ?? null)
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Student submissions load failed',
      )
    } finally {
      setIsLoadingStudentSubmissions(false)
    }
  }

  async function handleLoadSupervisorSubmissions(supervisorId = session?.user.id) {
    if (!supervisorId) {
      return
    }
    setIsLoadingSupervisorSubmissions(true)
    try {
      const items = await fetchSupervisorSubmissions(supervisorId)
      setSupervisorSubmissions(items)
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Supervisor submissions load failed',
      )
    } finally {
      setIsLoadingSupervisorSubmissions(false)
    }
  }

  async function handleLoadDashboard() {
    const supervisorId = dashboardSupervisorId || submission?.supervisor_id
    if (!supervisorId) {
      setMessage('No supervisor ID is available for dashboard loading.')
      return
    }
    setIsLoadingDashboard(true)
    try {
      const dashboard = await fetchSupervisorDashboard(supervisorId)
      setSupervisorDashboard(dashboard)
      setDashboardSupervisorId(supervisorId)
      setMessage('Supervisor dashboard loaded.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Dashboard load failed')
    } finally {
      setIsLoadingDashboard(false)
    }
  }

  async function handleOpenMarkdown(versionId: string) {
    if (!submission) {
      return
    }
    setMessage(null)
    try {
      const content = await fetchThesisVersionMarkdown(submission.id, versionId)
      const version = submission.versions.find((item) => item.id === versionId)
      setMarkdownPreview({
        title: version?.original_filename ?? 'Markdown review copy',
        content,
      })
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Markdown load failed')
    }
  }

  async function handleConvertMarkdown(versionId: string) {
    if (!submission) {
      return
    }
    setMessage('Generating Markdown review copy.')
    try {
      const updated = await convertThesisVersionMarkdown(submission.id, versionId)
      setSubmission(updated)
      setStudentSubmissions((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      )
      setMessage('Markdown review copy generated.')
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Markdown conversion failed',
      )
    }
  }

  async function handleAssignStudentSupervisor(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsAssigningSupervisor(true)
    setMessage(null)
    try {
      const assignment = await assignStudentToSupervisor({
        ...assignmentForm,
        assigned_by_username: session?.user.username,
      })
      setMessage(`${assignment.student_name} assigned to ${assignment.supervisor_name}.`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Assignment failed')
    } finally {
      setIsAssigningSupervisor(false)
    }
  }

  if (!session) {
    return (
      <LoginPage
        apiState={apiState}
        loginRole={loginRole}
        setLoginRole={setLoginRole}
        loginUsername={loginUsername}
        setLoginUsername={setLoginUsername}
        loginPassword={loginPassword}
        setLoginPassword={setLoginPassword}
        isLoggingIn={isLoggingIn}
        message={message}
        onLogin={handleLogin}
      />
    )
  }

  const queueStats = {
    pending: reviewQueue.length,
    high: reviewQueue.filter((item) => item.risk_level === 'high').length,
    medium: reviewQueue.filter((item) => item.risk_level === 'medium').length,
  }

  return (
    <main className="g-sidenav-show app-shell min-vh-100">
      <aside className="sidenav navbar navbar-vertical navbar-expand-xs border-0 border-radius-xl my-3 fixed-start ms-3 app-sidenav">
        <div className="sidenav-header px-3 pt-3">
          <div className="sidenav-brand">
            <span className={`role-mark role-mark-sm ${getRoleOption(session.user.role).accent}`}>
              HS
            </span>
            <div>
              <span className="navbar-brand m-0 text-white font-weight-bold">HITL-SVF</span>
              <p className="text-xs text-white-50 mt-1 mb-0">{roleLabels[session.user.role]}</p>
            </div>
          </div>
        </div>
        <hr className="horizontal light mt-0 mb-2" />
        <div className="collapse navbar-collapse w-auto h-auto">
          <ul className="navbar-nav">
            {navItems.map((item) => (
              <li className="nav-item" key={item.key}>
                <button
                  type="button"
                  className={`nav-link text-white border-0 w-100 text-start ${
                    activePage === item.key ? 'active bg-gradient-primary' : ''
                  }`}
                  onClick={() => setActivePage(item.key)}
                >
                  <span className="nav-link-text ms-1">{item.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </aside>

      <section className="main-content position-relative max-height-vh-100 h-100 border-radius-lg">
        <nav className="navbar navbar-main navbar-expand-lg px-0 mx-4 app-topbar border-radius-xl">
          <div className="container-fluid py-1 px-3">
            <div>
              <p className="text-xs text-secondary mb-0">Signed in as</p>
              <h1 className="h5 mb-0">{session.user.name}</h1>
            </div>
            <div className="d-flex align-items-center gap-2">
              <span className={statusClasses[apiState.status]}>{apiState.status}</span>
              <button
                className="btn btn-outline-primary btn-sm mb-0"
                type="button"
                onClick={() => {
                  setSession(null)
                  setActivePage('dashboard')
                  setLoginUsername(getRoleOption(loginRole).demoUsername)
                  setLoginPassword(getRoleOption(loginRole).demoPassword)
                }}
              >
                Sign out
              </button>
            </div>
          </div>
        </nav>

        <div className="container-fluid py-4">
          {message && (
            <div className="alert alert-info text-white shadow-sm" role="status">
              {message}
            </div>
          )}

          {activePage === 'dashboard' && (
            <DashboardPage
              session={session}
              submission={submission}
              latestAnalysis={latestAnalysis}
              scoringResult={scoringResult}
              queueStats={queueStats}
            />
          )}

          {activePage === 'student' && can('submission:create') && (
            <StudentPage
              form={form}
              setForm={setForm}
              submission={submission}
              studentSubmissions={studentSubmissions}
              selectedFile={selectedFile}
              setSelectedFile={setSelectedFile}
              latestAnalysis={latestAnalysis}
              scoringResult={scoringResult}
              studentFeedback={studentFeedback}
              assignedSupervisors={assignedSupervisors}
              isCreating={isCreating}
              isUploading={isUploading}
              isAnalyzing={isAnalyzing}
              isVerifying={isVerifying}
              isScoring={isScoring}
              isLoadingFeedback={isLoadingFeedback}
              isLoadingAssignedSupervisors={isLoadingAssignedSupervisors}
              isLoadingStudentSubmissions={isLoadingStudentSubmissions}
              onCreateSubmission={handleCreateSubmission}
              onUpload={handleUpload}
              onAnalyze={handleAnalyze}
              onRefreshAnalysis={handleRefreshAnalysis}
              onVerifyReferences={handleVerifyReferences}
              onScoreAndRoute={handleScoreAndRoute}
              onLoadFeedback={handleLoadFeedback}
              onLoadAssignedSupervisors={handleLoadAssignedSupervisors}
              onLoadStudentSubmissions={handleLoadStudentSubmissions}
              onSelectSubmission={setSubmission}
              onOpenMarkdown={handleOpenMarkdown}
              onConvertMarkdown={handleConvertMarkdown}
            />
          )}

          {activePage === 'supervisor' && can('review_queue:view') && (
            <SupervisorPage
              canDecide={can('review_queue:decide')}
              reviewQueue={reviewQueue}
              supervisorSubmissions={supervisorSubmissions}
              reviewDetail={reviewDetail}
              decisionForm={decisionForm}
              setDecisionForm={setDecisionForm}
              supervisorDashboard={supervisorDashboard}
              dashboardSupervisorId={dashboardSupervisorId}
              setDashboardSupervisorId={setDashboardSupervisorId}
              isLoadingQueue={isLoadingQueue}
              isSubmittingDecision={isSubmittingDecision}
              isLoadingDashboard={isLoadingDashboard}
              isLoadingSupervisorSubmissions={isLoadingSupervisorSubmissions}
              onRefreshQueue={handleRefreshQueue}
              onOpenReview={handleOpenReview}
              onSubmitDecision={handleSubmitDecision}
              onLoadDashboard={handleLoadDashboard}
              onLoadSupervisorSubmissions={handleLoadSupervisorSubmissions}
            />
          )}

          {activePage === 'admin' && can('users:manage') && (
            <AdminPage
              session={session}
              assignmentForm={assignmentForm}
              setAssignmentForm={setAssignmentForm}
              isAssigningSupervisor={isAssigningSupervisor}
              onAssignStudentSupervisor={handleAssignStudentSupervisor}
            />
          )}

          {activePage === 'examiner' && can('rubric:view') && (
            <ExaminerPage
              reviewQueue={reviewQueue}
              reviewDetail={reviewDetail}
              onRefreshQueue={handleRefreshQueue}
              onOpenReview={handleOpenReview}
              isLoadingQueue={isLoadingQueue}
            />
          )}

          {activePage === 'coordinator' && can('reports:view') && (
            <CoordinatorPage
              supervisorDashboard={supervisorDashboard}
              dashboardSupervisorId={dashboardSupervisorId}
              setDashboardSupervisorId={setDashboardSupervisorId}
              isLoadingDashboard={isLoadingDashboard}
              onLoadDashboard={handleLoadDashboard}
            />
          )}
        </div>
        {markdownPreview && (
          <div className="markdown-modal" role="dialog" aria-modal="true">
            <div className="markdown-modal-panel">
              <div className="markdown-modal-header">
                <div>
                  <p className="text-xs text-uppercase text-secondary font-weight-bold mb-1">
                    Markdown review copy
                  </p>
                  <h2 className="h5 mb-0">{markdownPreview.title}</h2>
                </div>
                <button
                  className="btn btn-outline-dark btn-sm mb-0"
                  type="button"
                  onClick={() => setMarkdownPreview(null)}
                >
                  Close
                </button>
              </div>
              <pre className="markdown-preview">{markdownPreview.content}</pre>
            </div>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
