import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'

import { assignStudentToSupervisor } from './api/admin'
import { login, type AuthSession, type UserRole } from './api/auth'
import {
  fetchStudentFeedback,
  type StudentFeedbackDetail,
} from './api/feedback'
import { fetchHealth, type HealthResponse } from './api/health'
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
  type ReferenceVerificationDetail,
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

type ApiState =
  | { status: 'checking' }
  | { status: 'connected'; data: HealthResponse }
  | { status: 'offline'; message: string }

type PageKey =
  | 'dashboard'
  | 'student'
  | 'supervisor'
  | 'admin'
  | 'examiner'
  | 'coordinator'

type FormState = {
  title: string
  student_name: string
  student_email: string
  programme: string
  supervisor_name: string
  supervisor_email: string
}

type DecisionFormState = {
  supervisor_name: string
  supervisor_email: string
  comments: string
}

type AssignmentFormState = {
  student_username: string
  supervisor_username: string
}

const initialForm: FormState = {
  title: '',
  student_name: '',
  student_email: '',
  programme: '',
  supervisor_name: '',
  supervisor_email: '',
}

const initialDecisionForm: DecisionFormState = {
  supervisor_name: '',
  supervisor_email: '',
  comments: '',
}

const initialAssignmentForm: AssignmentFormState = {
  student_username: 'student',
  supervisor_username: 'supervisor',
}

const roleOptions: Array<{
  role: UserRole
  title: string
  description: string
  accent: string
  initials: string
  demoUsername: string
  demoPassword: string
}> = [
  {
    role: 'student',
    title: 'Student',
    description: 'Upload thesis versions, run checks, and read feedback.',
    accent: 'role-accent-student',
    initials: 'ST',
    demoUsername: 'student',
    demoPassword: 'Student@123',
  },
  {
    role: 'supervisor',
    title: 'Supervisor',
    description: 'Review routed cases and record expert decisions.',
    accent: 'role-accent-supervisor',
    initials: 'SV',
    demoUsername: 'supervisor',
    demoPassword: 'Supervisor@123',
  },
  {
    role: 'admin',
    title: 'Admin',
    description: 'Manage roles, permissions, settings, and audit views.',
    accent: 'role-accent-admin',
    initials: 'AD',
    demoUsername: 'admin',
    demoPassword: 'Admin@123',
  },
  {
    role: 'examiner',
    title: 'Examiner',
    description: 'Inspect evidence and rubric outcomes without final override.',
    accent: 'role-accent-examiner',
    initials: 'EX',
    demoUsername: 'examiner',
    demoPassword: 'Examiner@123',
  },
  {
    role: 'programme_coordinator',
    title: 'Coordinator',
    description: 'Track programme workload, reports, and review coverage.',
    accent: 'role-accent-coordinator',
    initials: 'PC',
    demoUsername: 'coordinator',
    demoPassword: 'Coordinator@123',
  },
]

const roleLabels: Record<UserRole, string> = {
  student: 'Student',
  supervisor: 'Supervisor',
  admin: 'Admin',
  examiner: 'Examiner',
  programme_coordinator: 'Programme Coordinator',
}

const riskClasses: Record<string, string> = {
  low: 'bg-gradient-success',
  medium: 'bg-gradient-warning',
  high: 'bg-gradient-danger',
}

const statusClasses: Record<ApiState['status'], string> = {
  checking: 'badge bg-gradient-secondary',
  connected: 'badge bg-gradient-success',
  offline: 'badge bg-gradient-warning',
}

function formatBytes(bytes: number | null): string {
  if (bytes === null) return 'Unknown size'
  if (bytes < 1024) return `${bytes} B`
  return `${(bytes / 1024).toFixed(1)} KB`
}

function formatPermission(permission: string): string {
  return permission.replaceAll(':', ' ').replaceAll('_', ' ')
}

function getRoleOption(role: UserRole) {
  return roleOptions.find((option) => option.role === role) ?? roleOptions[0]
}

function App() {
  const [session, setSession] = useState<AuthSession | null>(null)
  const [activePage, setActivePage] = useState<PageKey>('dashboard')
  const [apiState, setApiState] = useState<ApiState>({ status: 'checking' })
  const [loginRole, setLoginRole] = useState<UserRole>('student')
  const [loginUsername, setLoginUsername] = useState('student')
  const [loginPassword, setLoginPassword] = useState('Student@123')
  const [isLoggingIn, setIsLoggingIn] = useState(false)

  const [form, setForm] = useState<FormState>(initialForm)
  const [submission, setSubmission] = useState<SubmissionDetail | null>(null)
  const [studentSubmissions, setStudentSubmissions] = useState<
    SubmissionDetail[]
  >([])
  const [supervisorSubmissions, setSupervisorSubmissions] = useState<
    SubmissionDetail[]
  >([])
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [latestAnalysis, setLatestAnalysis] =
    useState<ParsedDocumentDetail | null>(null)
  const [scoringResult, setScoringResult] = useState<ScoringResult | null>(null)
  const [reviewQueue, setReviewQueue] = useState<ReviewQueueSummary[]>([])
  const [reviewDetail, setReviewDetail] = useState<ReviewQueueDetail | null>(null)
  const [studentFeedback, setStudentFeedback] = useState<StudentFeedbackDetail[]>(
    [],
  )
  const [assignedSupervisors, setAssignedSupervisors] = useState<
    AssignedSupervisor[]
  >([])
  const [supervisorDashboard, setSupervisorDashboard] =
    useState<SupervisorDashboard | null>(null)
  const [dashboardSupervisorId, setDashboardSupervisorId] = useState('')
  const [decisionForm, setDecisionForm] =
    useState<DecisionFormState>(initialDecisionForm)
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
  const [isLoadingAssignedSupervisors, setIsLoadingAssignedSupervisors] =
    useState(false)
  const [isLoadingStudentSubmissions, setIsLoadingStudentSubmissions] =
    useState(false)
  const [isLoadingSupervisorSubmissions, setIsLoadingSupervisorSubmissions] =
    useState(false)
  const [isLoadingDashboard, setIsLoadingDashboard] = useState(false)
  const [isAssigningSupervisor, setIsAssigningSupervisor] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [markdownPreview, setMarkdownPreview] = useState<{
    title: string
    content: string
  } | null>(null)

  useEffect(() => {
    let isMounted = true
    fetchHealth()
      .then((data) => {
        if (isMounted) setApiState({ status: 'connected', data })
      })
      .catch((error: unknown) => {
        const detail =
          error instanceof Error ? error.message : 'Unable to reach the API'
        if (isMounted) setApiState({ status: 'offline', message: detail })
      })
    return () => {
      isMounted = false
    }
  }, [])

  const permissions = useMemo(
    () => new Set(session?.permissions ?? []),
    [session],
  )
  const can = useCallback(
    (permission: string) => permissions.has(permission),
    [permissions],
  )

  const navItems = useMemo(() => {
    const items: Array<{ key: PageKey; label: string; permission: string }> = [
      { key: 'dashboard', label: 'Dashboard', permission: 'dashboard:view' },
      { key: 'student', label: 'Student Page', permission: 'submission:create' },
      {
        key: 'supervisor',
        label: 'Supervisor Page',
        permission: 'review_queue:view',
      },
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

  async function handleSubmitDecision(
    decisionType: ExpertDecisionPayload['decision_type'],
  ) {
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
        error instanceof Error
          ? error.message
          : 'Assigned supervisor load failed',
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
        error instanceof Error
          ? error.message
          : 'Supervisor submissions load failed',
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
      setMessage(
        `${assignment.student_name} assigned to ${assignment.supervisor_name}.`,
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Assignment failed')
    } finally {
      setIsAssigningSupervisor(false)
    }
  }

  if (!session) {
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
                        Human-in-the-loop verification
                      </p>
                      <h1 className="auth-title">HITL-SVF</h1>
                      <p className="auth-copy">
                        Role-based thesis verification for students, supervisors,
                        reviewers, and programme administrators.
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
                      <form onSubmit={handleLogin}>
                        <label className="form-label">Role</label>
                        <select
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
                        <label className="form-label">Username</label>
                        <input
                          className="form-control"
                          type="text"
                          value={loginUsername}
                          onChange={(event) => setLoginUsername(event.target.value)}
                        />
                        <label className="form-label mt-3">Password</label>
                        <input
                          className="form-control"
                          type="password"
                          value={loginPassword}
                          onChange={(event) => setLoginPassword(event.target.value)}
                        />
                        {message && (
                          <div className="alert alert-warning mt-3 py-2">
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
                          <small className="text-primary">
                            {option.demoUsername}
                          </small>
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
              <span className="navbar-brand m-0 text-white font-weight-bold">
                HITL-SVF
              </span>
              <p className="text-xs text-white-50 mt-1 mb-0">
                {roleLabels[session.user.role]}
              </p>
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
              <span className={statusClasses[apiState.status]}>
                {apiState.status}
              </span>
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
            <div className="alert alert-info text-white shadow-sm">{message}</div>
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

function DashboardPage({
  session,
  submission,
  latestAnalysis,
  scoringResult,
  queueStats,
}: {
  session: AuthSession
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  queueStats: { pending: number; high: number; medium: number }
}) {
  return (
    <div className="row g-4">
      <div className="col-12">
        <div className="page-hero">
          <div>
            <p className="text-xs text-uppercase text-secondary font-weight-bold mb-1">
              Role dashboard
            </p>
            <h2 className="h3 mb-2">{roleLabels[session.user.role]}</h2>
            <p className="text-sm text-secondary mb-0">
              Permissions are scoped by role. AI checks can support routing, but
              uncertain and risky academic cases remain in human review.
            </p>
          </div>
          <span className={`role-mark ${getRoleOption(session.user.role).accent}`}>
            {getRoleOption(session.user.role).initials}
          </span>
        </div>
      </div>
      {[
        ['Current submission', submission?.status ?? 'None'],
        ['Latest analysis', latestAnalysis?.status ?? 'Not run'],
        ['Rubric score', scoringResult ? `${scoringResult.rubric_score.total_score}/20` : 'None'],
        ['Pending reviews', String(queueStats.pending)],
      ].map(([label, value]) => (
        <div className="col-md-3" key={label}>
          <div className="card metric-card">
            <div className="card-body">
              <p className="text-sm text-secondary mb-1">{label}</p>
              <h3 className="h4 mb-0">{value}</h3>
            </div>
          </div>
        </div>
      ))}
      <div className="col-lg-7">
        <div className="card h-100">
          <div className="card-header pb-0">
            <h3 className="h6">Permissions</h3>
          </div>
          <div className="card-body pt-3">
            <div className="d-flex flex-wrap gap-2">
              {session.permissions.map((permission) => (
                <span className="badge bg-gradient-secondary" key={permission}>
                  {formatPermission(permission)}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
      <div className="col-lg-5">
        <div className="card h-100">
          <div className="card-header pb-0">
            <h3 className="h6">Review pressure</h3>
          </div>
          <div className="card-body pt-3">
            <p className="text-sm mb-2">High risk: {queueStats.high}</p>
            <p className="text-sm mb-0">Medium risk: {queueStats.medium}</p>
          </div>
        </div>
      </div>
    </div>
  )
}

function StudentPage(props: {
  form: FormState
  setForm: (form: FormState) => void
  submission: SubmissionDetail | null
  studentSubmissions: SubmissionDetail[]
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  latestAnalysis: ParsedDocumentDetail | null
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
  onScoreAndRoute: () => void
  onLoadFeedback: () => void
  onLoadAssignedSupervisors: () => void
  onLoadStudentSubmissions: () => void
  onSelectSubmission: (submission: SubmissionDetail) => void
  onOpenMarkdown: (versionId: string) => void
  onConvertMarkdown: (versionId: string) => void
}) {
  const {
    form,
    setForm,
    submission,
    studentSubmissions,
    selectedFile,
    setSelectedFile,
    latestAnalysis,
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
      state: latestVersion ? `Version ${latestVersion.version_number}` : submission ? 'Next' : 'Waiting',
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
      <PageIntro
        eyebrow="Student workspace"
        title="Submit and verify thesis drafts"
        copy="Create versioned submissions, upload draft files, run reference checks, and read feedback after supervisor review."
      />
      <WorkflowSteps steps={workflowSteps} />
      <div className="row g-4">
        <div className="col-lg-8">
          <CurrentSubmissionCard
            form={form}
            setForm={setForm}
            submission={submission}
            selectedFile={selectedFile}
            setSelectedFile={setSelectedFile}
            latestAnalysis={latestAnalysis}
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
          <StudentDetailsPanel
            activeTab={activeDetailTab}
            onChangeTab={setActiveDetailTab}
            submission={submission}
            latestAnalysis={latestAnalysis}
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

function WorkflowSteps({
  steps,
}: {
  steps: Array<{ label: string; state: string; complete: boolean; active: boolean }>
}) {
  return (
    <div className="workflow-steps">
      {steps.map((step) => (
        <div
          className={`workflow-step ${
            step.complete ? 'workflow-step-complete' : ''
          } ${step.active ? 'workflow-step-active' : ''}`}
          key={step.label}
        >
          <span className="workflow-step-dot" />
          <span>
            <strong>{step.label}</strong>
            <small>{step.state}</small>
          </span>
        </div>
      ))}
    </div>
  )
}

function CurrentSubmissionCard(props: {
  form: FormState
  setForm: (form: FormState) => void
  submission: SubmissionDetail | null
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  isCreating: boolean
  isUploading: boolean
  isAnalyzing: boolean
  isVerifying: boolean
  isScoring: boolean
  canUpload: boolean
  canAnalyze: boolean
  canVerify: boolean
  canScore: boolean
  onCreateSubmission: (event: FormEvent<HTMLFormElement>) => void
  onUpload: () => void
  onAnalyze: () => void
  onRefreshAnalysis: () => void
  onVerifyReferences: () => void
  onScoreAndRoute: () => void
}) {
  const {
    form,
    setForm,
    submission,
    selectedFile,
    setSelectedFile,
    latestAnalysis,
    scoringResult,
  } = props
  const latestVersion = submission?.versions.at(-1) ?? null
  const actionTitle = !submission
    ? 'Create your submission'
    : !latestVersion
      ? 'Upload the first thesis version'
      : !latestAnalysis
        ? 'Run the thesis analysis'
        : !scoringResult
          ? 'Verify references and route'
          : 'Check supervisor feedback'
  const actionCopy = !submission
    ? 'Start by entering the thesis details. A supervisor assignment is required before the backend accepts the submission.'
    : !latestVersion
      ? 'Attach the latest thesis draft so this submission has an auditable version record.'
      : !latestAnalysis
        ? 'Parse the uploaded thesis to extract citations, references, and review evidence.'
        : !scoringResult
          ? 'Run reference verification first, then score and route the submission for review where needed.'
          : 'Automated checks are recorded. Feedback appears after supervisor review when the submission is routed.'

  return (
    <div className="card student-action-card">
      <div className="card-header card-heading d-flex align-items-start justify-content-between gap-3">
        <div>
          <p className="text-uppercase text-xs font-weight-bold text-secondary mb-1">
            Current submission
          </p>
          <h2 className="h5 mb-0">{actionTitle}</h2>
        </div>
        {submission && <span className="badge bg-gradient-info">{submission.status}</span>}
      </div>
      <div className="card-body pt-2">
        <p className="text-sm text-secondary">{actionCopy}</p>
        {!submission ? (
          <form onSubmit={props.onCreateSubmission}>
            <div className="row g-3">
              <div className="col-12">
                <label className="form-label">Thesis title</label>
                <input
                  required
                  className="form-control"
                  value={form.title}
                  onChange={(event) => setForm({ ...form, title: event.target.value })}
                />
              </div>
              <div className="col-md-6">
                <label className="form-label">Student name</label>
                <input
                  required
                  className="form-control"
                  value={form.student_name}
                  onChange={(event) =>
                    setForm({ ...form, student_name: event.target.value })
                  }
                />
              </div>
              <div className="col-md-6">
                <label className="form-label">Student email</label>
                <input
                  required
                  type="email"
                  className="form-control"
                  value={form.student_email}
                  onChange={(event) =>
                    setForm({ ...form, student_email: event.target.value })
                  }
                />
              </div>
              <div className="col-md-4">
                <label className="form-label">Programme</label>
                <input
                  className="form-control"
                  value={form.programme}
                  onChange={(event) =>
                    setForm({ ...form, programme: event.target.value })
                  }
                />
              </div>
              <div className="col-md-4">
                <label className="form-label">Supervisor name</label>
                <input
                  className="form-control"
                  value={form.supervisor_name}
                  onChange={(event) =>
                    setForm({ ...form, supervisor_name: event.target.value })
                  }
                />
              </div>
              <div className="col-md-4">
                <label className="form-label">Supervisor email</label>
                <input
                  type="email"
                  className="form-control"
                  value={form.supervisor_email}
                  onChange={(event) =>
                    setForm({ ...form, supervisor_email: event.target.value })
                  }
                />
              </div>
            </div>
            <button className="btn bg-gradient-dark mt-4 mb-0" disabled={props.isCreating}>
              {props.isCreating ? 'Creating...' : 'Create submission'}
            </button>
          </form>
        ) : (
          <>
            <div className="upload-zone">
              <input
                type="file"
                className="form-control"
                disabled={props.isUploading}
                onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
              />
              {selectedFile ? (
                <p className="text-sm text-secondary mt-2 mb-0">
                  {selectedFile.name} ({formatBytes(selectedFile.size)})
                </p>
              ) : (
                <p className="text-xs text-secondary mt-2 mb-0">
                  Upload a new draft whenever the thesis changes.
                </p>
              )}
            </div>
            <div className="d-flex flex-wrap gap-2">
              {!latestVersion && (
                <button className="btn bg-gradient-dark mb-0" disabled={!props.canUpload} onClick={props.onUpload}>
                  {props.isUploading ? 'Uploading...' : 'Upload version'}
                </button>
              )}
              {latestVersion && !latestAnalysis && (
                <button className="btn bg-gradient-dark mb-0" disabled={!props.canAnalyze} onClick={props.onAnalyze}>
                  {props.isAnalyzing ? 'Analyzing...' : 'Run analysis'}
                </button>
              )}
              {latestAnalysis && !scoringResult && (
                <button className="btn bg-gradient-dark mb-0" disabled={!props.canVerify} onClick={props.onVerifyReferences}>
                  {props.isVerifying ? 'Verifying...' : 'Verify references'}
                </button>
              )}
              {latestAnalysis && !scoringResult && (
                <button className="btn btn-outline-dark mb-0" disabled={!props.canScore} onClick={props.onScoreAndRoute}>
                  {props.isScoring ? 'Scoring...' : 'Score and route'}
                </button>
              )}
              {latestVersion && (
                <button className="btn btn-outline-dark mb-0" disabled={!props.canUpload} onClick={props.onUpload}>
                  {props.isUploading ? 'Uploading...' : 'Upload new version'}
                </button>
              )}
              {latestVersion && (
                <button className="btn btn-outline-dark mb-0" disabled={!submission} onClick={props.onRefreshAnalysis}>
                  Refresh analysis
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

function SubmissionStatusSummary({
  submission,
  latestAnalysis,
  scoringResult,
  feedbackCount,
}: {
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  feedbackCount: number
}) {
  const latestVersion = submission?.versions.at(-1) ?? null

  return (
    <div className="card mt-4">
      <div className="card-header card-heading">
        <h2 className="h5 mb-0">Status Summary</h2>
      </div>
      <div className="card-body pt-2">
        {!submission ? (
          <p className="text-sm text-secondary mb-0">
            No submission yet. Create your first thesis submission to begin verification.
          </p>
        ) : (
          <div className="row g-3">
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Submission</p>
                <strong>{submission.status}</strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Latest version</p>
                <strong>{latestVersion ? `v${latestVersion.version_number}` : 'None'}</strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Risk</p>
                <strong>
                  {scoringResult ? `${scoringResult.risk_assessment.risk_level}` : 'Pending'}
                </strong>
              </div>
            </div>
            <div className="col-md-3 col-6">
              <div className="metric-box compact-metric">
                <p className="text-xs text-secondary mb-1">Feedback</p>
                <strong>{feedbackCount > 0 ? `${feedbackCount} item` : 'Pending'}</strong>
              </div>
            </div>
            {latestAnalysis && (
              <div className="col-12">
                <p className="text-sm text-secondary mb-0">
                  Analysis found {latestAnalysis.citation_count} citations and{' '}
                  {latestAnalysis.reference_count} references. Automated checks support review
                  and do not replace supervisor judgement.
                </p>
              </div>
            )}
            {scoringResult && (
              <div className="col-12">
                <div className="d-flex flex-wrap align-items-center gap-2">
                  <span className="badge bg-gradient-secondary">
                    {scoringResult.rubric_score.total_score}/20 rubric score
                  </span>
                  <span className={`badge ${riskClasses[scoringResult.risk_assessment.risk_level] ?? 'bg-gradient-secondary'}`}>
                    {scoringResult.risk_assessment.risk_level} risk
                  </span>
                  <span className="badge bg-gradient-info">
                    {scoringResult.risk_assessment.routing_decision.replaceAll('_', ' ')}
                  </span>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

function StudentFeedbackPanel({
  feedback,
  isLoadingFeedback,
  onLoadFeedback,
}: {
  feedback: StudentFeedbackDetail[]
  isLoadingFeedback: boolean
  onLoadFeedback: () => void
}) {
  return (
    <div className="card mt-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">Feedback</h2>
        <button className="btn btn-outline-dark btn-sm mb-0" onClick={onLoadFeedback} disabled={isLoadingFeedback}>
          {isLoadingFeedback ? 'Loading...' : 'Load'}
        </button>
      </div>
      <div className="card-body pt-2">
        {feedback.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            Feedback will appear after your supervisor reviews a routed submission.
          </p>
        ) : (
          feedback.map((item) => (
            <div className="feedback-item" key={item.id}>
              <span className="badge bg-gradient-info">{item.decision_status}</span>
              <p className="text-sm mt-2 mb-1">{item.summary}</p>
              <p className="text-xs text-secondary mb-0">
                {item.revision_suggestions.join(' ')}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function StudentSubmissionList({
  submission,
  studentSubmissions,
  isLoadingStudentSubmissions,
  onLoadStudentSubmissions,
  onSelectSubmission,
}: {
  submission: SubmissionDetail | null
  studentSubmissions: SubmissionDetail[]
  isLoadingStudentSubmissions: boolean
  onLoadStudentSubmissions: () => void
  onSelectSubmission: (submission: SubmissionDetail) => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">My Submissions</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadStudentSubmissions}
          disabled={isLoadingStudentSubmissions}
        >
          {isLoadingStudentSubmissions ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body pt-2">
        {studentSubmissions.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No submissions yet. Create your first thesis submission to begin verification.
          </p>
        ) : (
          studentSubmissions.map((item) => (
            <button
              className={`submission-list-item submission-list-item-compact ${
                submission?.id === item.id ? 'submission-list-item-active' : ''
              }`}
              key={item.id}
              type="button"
              onClick={() => onSelectSubmission(item)}
            >
              <span>
                <strong>{item.title}</strong>
                <small>
                  {item.versions.length} version{item.versions.length === 1 ? '' : 's'}
                </small>
              </span>
              <span className="badge bg-gradient-info">{item.status}</span>
            </button>
          ))
        )}
      </div>
    </div>
  )
}

function AssignedSupervisorPanel({
  assignedSupervisors,
  isLoadingAssignedSupervisors,
  onLoadAssignedSupervisors,
}: {
  assignedSupervisors: AssignedSupervisor[]
  isLoadingAssignedSupervisors: boolean
  onLoadAssignedSupervisors: () => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex align-items-center justify-content-between">
        <h2 className="h5 mb-0">Supervisor</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={onLoadAssignedSupervisors}
          disabled={isLoadingAssignedSupervisors}
        >
          {isLoadingAssignedSupervisors ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body pt-2">
        {assignedSupervisors.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No active supervisor assignment loaded yet. Ask an admin to assign a
            supervisor before submitting.
          </p>
        ) : (
          assignedSupervisors.map((supervisor) => (
            <div className="assigned-supervisor assigned-supervisor-compact" key={supervisor.assignment_id}>
              <div>
                <p className="text-sm font-weight-bold mb-1">
                  {supervisor.supervisor_name}
                </p>
                <p className="text-xs text-secondary mb-0">
                  {supervisor.supervisor_email}
                </p>
              </div>
              <span className="badge bg-gradient-success">active</span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function StudentDetailsPanel({
  activeTab,
  onChangeTab,
  submission,
  latestAnalysis,
  scoringResult,
  assignedSupervisors,
  onOpenMarkdown,
  onConvertMarkdown,
}: {
  activeTab: 'metadata' | 'versions' | 'analysis' | 'supervisor'
  onChangeTab: (tab: 'metadata' | 'versions' | 'analysis' | 'supervisor') => void
  submission: SubmissionDetail | null
  latestAnalysis: ParsedDocumentDetail | null
  scoringResult: ScoringResult | null
  assignedSupervisors: AssignedSupervisor[]
  onOpenMarkdown: (versionId: string) => void
  onConvertMarkdown: (versionId: string) => void
}) {
  const tabs: Array<typeof activeTab> = ['metadata', 'versions', 'analysis', 'supervisor']

  return (
    <div className="card student-details-card">
      <div className="card-header card-heading d-flex flex-wrap align-items-center justify-content-between gap-3">
        <div>
          <p className="text-uppercase text-xs font-weight-bold text-secondary mb-1">
            Details
          </p>
          <h2 className="h5 mb-0">Evidence and version history</h2>
        </div>
        <div className="detail-tabs" role="tablist" aria-label="Student details">
          {tabs.map((tab) => (
            <button
              className={`detail-tab ${activeTab === tab ? 'detail-tab-active' : ''}`}
              key={tab}
              type="button"
              onClick={() => onChangeTab(tab)}
            >
              {tab}
            </button>
          ))}
        </div>
      </div>
      <div className="card-body pt-2">
        {!submission ? (
          <p className="text-sm text-secondary mb-0">
            Submission details will appear after a thesis record is created.
          </p>
        ) : (
          <>
            {activeTab === 'metadata' && (
              <div className="row g-3">
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Title</p>
                    <p className="text-sm font-weight-bold mb-0">{submission.title}</p>
                  </div>
                </div>
                <div className="col-md-3">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Programme</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.programme || 'Not provided'}
                    </p>
                  </div>
                </div>
                <div className="col-md-3">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Status</p>
                    <p className="text-sm font-weight-bold mb-0">{submission.status}</p>
                  </div>
                </div>
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Student</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.student_name}
                    </p>
                    <p className="text-xs text-secondary mb-0">
                      {submission.student_email}
                    </p>
                  </div>
                </div>
                <div className="col-md-6">
                  <div className="metric-box">
                    <p className="text-xs text-secondary mb-1">Named supervisor</p>
                    <p className="text-sm font-weight-bold mb-0">
                      {submission.supervisor_name || 'Not provided'}
                    </p>
                    <p className="text-xs text-secondary mb-0">
                      {submission.supervisor_email || 'No email recorded'}
                    </p>
                  </div>
                </div>
              </div>
            )}
            {activeTab === 'versions' && (
              <>
                {submission.versions.length === 0 ? (
                  <p className="text-sm text-secondary mb-0">
                    No versions uploaded yet. Upload the latest thesis draft to continue.
                  </p>
                ) : (
                  submission.versions.map((version) => (
                    <div className="version-row" key={version.id}>
                      <div>
                        <p className="text-sm font-weight-bold mb-1">
                          Version {version.version_number}
                        </p>
                        <p className="text-xs text-secondary mb-1">
                          {version.original_filename} · {formatBytes(version.file_size_bytes)}
                        </p>
                        <span
                          className={`badge ${
                            version.markdown_status === 'converted'
                              ? 'bg-gradient-success'
                              : version.markdown_status === 'failed'
                                ? 'bg-gradient-danger'
                                : 'bg-gradient-secondary'
                          }`}
                        >
                          Markdown {version.markdown_status}
                        </span>
                        {version.markdown_engine && (
                          <span className="badge bg-gradient-secondary ms-2">
                            {version.markdown_engine}
                          </span>
                        )}
                        {version.markdown_error && (
                          <p className="text-xs text-danger mt-2 mb-0">
                            {version.markdown_error}
                          </p>
                        )}
                      </div>
                      {version.markdown_status === 'converted' ? (
                        <button
                          className="btn btn-outline-dark btn-sm mb-0"
                          type="button"
                          onClick={() => onOpenMarkdown(version.id)}
                        >
                          Review MD
                        </button>
                      ) : (
                        <button
                          className="btn btn-outline-primary btn-sm mb-0"
                          type="button"
                          onClick={() => onConvertMarkdown(version.id)}
                        >
                          Generate MD
                        </button>
                      )}
                    </div>
                  ))
                )}
              </>
            )}
            {activeTab === 'analysis' && (
              <>
                {!latestAnalysis ? (
                  <p className="text-sm text-secondary mb-0">
                    Run analysis after uploading a version to see citation and reference evidence.
                  </p>
                ) : (
                  <>
                    <div className="row text-center g-3">
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.citation_count}</h4>
                          <p className="text-xs text-secondary mb-0">Citations</p>
                        </div>
                      </div>
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.reference_count}</h4>
                          <p className="text-xs text-secondary mb-0">References</p>
                        </div>
                      </div>
                      <div className="col-md-4">
                        <div className="metric-box">
                          <h4 className="h5 mb-0">{latestAnalysis.paragraph_count}</h4>
                          <p className="text-xs text-secondary mb-0">Paragraphs</p>
                        </div>
                      </div>
                    </div>
                    {latestAnalysis.uncertainty_flags.length > 0 && (
                      <div className="mt-3 d-flex flex-wrap gap-2">
                        {latestAnalysis.uncertainty_flags.map((flag) => (
                          <span className="badge bg-gradient-warning" key={flag}>
                            {flag.replaceAll('_', ' ')}
                          </span>
                        ))}
                      </div>
                    )}
                  </>
                )}
                {scoringResult && (
                  <div className="analysis-routing mt-4">
                    <div>
                      <p className="text-sm text-secondary mb-0">Rubric score</p>
                      <h4 className="h3 mb-0">{scoringResult.rubric_score.total_score}/20</h4>
                    </div>
                    <div>
                      <span className={`badge ${riskClasses[scoringResult.risk_assessment.risk_level] ?? 'bg-gradient-secondary'}`}>
                        {scoringResult.risk_assessment.risk_level} risk
                      </span>
                      <p className="text-sm text-secondary mt-2 mb-0">
                        {scoringResult.risk_assessment.explanation}
                      </p>
                    </div>
                  </div>
                )}
              </>
            )}
            {activeTab === 'supervisor' && (
              <>
                {assignedSupervisors.length === 0 ? (
                  <p className="text-sm text-secondary mb-0">
                    No active supervisor assignment loaded yet. A supervisor assignment is
                    required before submission.
                  </p>
                ) : (
                  assignedSupervisors.map((supervisor) => (
                    <div className="assigned-supervisor" key={supervisor.assignment_id}>
                      <div>
                        <p className="text-sm font-weight-bold mb-1">
                          {supervisor.supervisor_name}
                        </p>
                        <p className="text-xs text-secondary mb-0">
                          {supervisor.supervisor_email} · @{supervisor.supervisor_username}
                        </p>
                      </div>
                      <span className="badge bg-gradient-success">active</span>
                    </div>
                  ))
                )}
              </>
            )}
          </>
        )}
      </div>
    </div>
  )
}

function SupervisorPage(props: {
  canDecide: boolean
  reviewQueue: ReviewQueueSummary[]
  supervisorSubmissions: SubmissionDetail[]
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: (form: DecisionFormState) => void
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingQueue: boolean
  isSubmittingDecision: boolean
  isLoadingDashboard: boolean
  isLoadingSupervisorSubmissions: boolean
  onRefreshQueue: () => void
  onOpenReview: (itemId: string) => void
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
  onLoadDashboard: () => void
  onLoadSupervisorSubmissions: () => void
}) {
  return (
    <>
      <PageIntro
        eyebrow="Supervisor workspace"
        title="Review routed academic risk"
        copy="Inspect evidence, compare rubric and verification signals, and record expert decisions with comments."
      />
      <div className="row g-4">
        <div className="col-lg-4">
          <SupervisorSubmissionList
            items={props.supervisorSubmissions}
            isLoading={props.isLoadingSupervisorSubmissions}
            onRefresh={props.onLoadSupervisorSubmissions}
          />
          <ReviewQueueList
            items={props.reviewQueue}
            isLoading={props.isLoadingQueue}
            onRefresh={props.onRefreshQueue}
            onOpen={props.onOpenReview}
          />
          <SupervisorDashboardPanel {...props} />
        </div>
        <div className="col-lg-8">
          <ReviewDetailPanel {...props} />
        </div>
      </div>
    </>
  )
}

function SupervisorSubmissionList({
  items,
  isLoading,
  onRefresh,
}: {
  items: SubmissionDetail[]
  isLoading: boolean
  onRefresh: () => void
}) {
  return (
    <div className="card mb-4">
      <div className="card-header card-heading d-flex justify-content-between align-items-center">
        <h2 className="h5 mb-0">Assigned Submissions</h2>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          onClick={onRefresh}
          disabled={isLoading}
          type="button"
        >
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body">
        {items.length === 0 ? (
          <p className="text-sm text-secondary mb-0">
            No submissions have been assigned to you yet.
          </p>
        ) : (
          items.map((item) => (
            <div className="submission-list-item" key={item.id}>
              <span>
                <strong>{item.title}</strong>
                <small>
                  {item.student_name} · {item.status} · {item.versions.length}{' '}
                  version{item.versions.length === 1 ? '' : 's'}
                </small>
              </span>
              <span className="badge bg-gradient-secondary">{item.status}</span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

function ReviewQueueList({
  items,
  isLoading,
  onRefresh,
  onOpen,
}: {
  items: ReviewQueueSummary[]
  isLoading: boolean
  onRefresh: () => void
  onOpen: (itemId: string) => void
}) {
  return (
    <div className="card">
      <div className="card-header card-heading d-flex justify-content-between align-items-center">
        <h2 className="h5 mb-0">Review Queue</h2>
        <button className="btn btn-outline-dark btn-sm mb-0" onClick={onRefresh} disabled={isLoading}>
          {isLoading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body">
        {items.length === 0 ? (
          <p className="text-sm text-secondary mb-0">No pending items loaded.</p>
        ) : (
          items.map((item) => (
            <button className="queue-button" type="button" key={item.id} onClick={() => onOpen(item.id)}>
              <div className="d-flex justify-content-between gap-3">
                <div>
                  <p className="text-sm font-weight-bold mb-1">{item.title}</p>
                  <p className="text-xs text-secondary mb-0">{item.student_name}</p>
                </div>
                <span className={`badge ${riskClasses[item.risk_level] ?? 'bg-gradient-secondary'}`}>
                  {item.risk_level}
                </span>
              </div>
              <p className="text-xs text-secondary mt-2 mb-0">{item.reason}</p>
            </button>
          ))
        )}
      </div>
    </div>
  )
}

function ReviewDetailPanel(props: {
  canDecide: boolean
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  setDecisionForm: (form: DecisionFormState) => void
  isSubmittingDecision: boolean
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
}) {
  const detail = props.reviewDetail
  if (!detail) {
    return (
      <div className="card">
        <div className="card-body p-4 empty-state">
          <h2 className="h5">Review Evidence</h2>
          <p className="text-sm text-secondary mb-0">
            Select a routed case to inspect citations, reference verification,
            scoring, and decision history.
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="card-header card-heading">
        <h2 className="h5">{detail.item.title}</h2>
        <p className="text-sm text-secondary mb-0">
          {detail.item.student_name} · {detail.item.status}
        </p>
      </div>
      <div className="card-body">
        <div className="row g-3 mb-4">
          <div className="col-md-3">
            <Metric label="Score" value={`${detail.rubric_score.total_score}/20`} />
          </div>
          <div className="col-md-3">
            <Metric label="Risk" value={detail.risk_assessment.risk_level} />
          </div>
          <div className="col-md-3">
            <Metric label="Confidence" value={`${Math.round(detail.risk_assessment.confidence * 100)}%`} />
          </div>
          <div className="col-md-3">
            <Metric label="Priority" value={detail.item.priority} />
          </div>
        </div>
        <p className="text-sm">{detail.risk_assessment.explanation}</p>
        <hr />
        <h3 className="h6">References</h3>
        <div className="evidence-list">
          {detail.parsed_document.references.slice(0, 6).map((reference) => (
            <div className="border-bottom py-3" key={reference.id}>
              <p className="text-sm font-weight-bold mb-1">
                {reference.title ?? 'Untitled reference'}
              </p>
              <p className="text-xs text-secondary mb-1">{reference.raw_text}</p>
              {reference.latest_verification && (
                <CrawlerEvidenceSummary verification={reference.latest_verification} />
              )}
            </div>
          ))}
        </div>
        {props.canDecide && (
          <>
            <hr />
            <h3 className="h6">Expert Decision</h3>
            <textarea
              className="form-control mb-3"
              rows={3}
              placeholder="Comments are required for reject or revision decisions"
              value={props.decisionForm.comments}
              onChange={(event) =>
                props.setDecisionForm({
                  ...props.decisionForm,
                  comments: event.target.value,
                })
              }
            />
            <div className="d-flex flex-wrap gap-2">
              <button className="btn bg-gradient-success mb-0" disabled={props.isSubmittingDecision} onClick={() => props.onSubmitDecision('approve')}>
                Approve
              </button>
              <button className="btn bg-gradient-warning mb-0" disabled={props.isSubmittingDecision} onClick={() => props.onSubmitDecision('revision_required')}>
                Revision
              </button>
              <button className="btn bg-gradient-danger mb-0" disabled={props.isSubmittingDecision} onClick={() => props.onSubmitDecision('reject')}>
                Reject
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

function CrawlerEvidenceSummary({
  verification,
}: {
  verification: ReferenceVerificationDetail
}) {
  const evidence = verification.evidence_json ?? {}
  const matchFeatures = evidence.match_features ?? {}
  const indexedSources = evidence.indexed_sources ?? []
  const searchedSources = evidence.searched_sources ?? [verification.source]
  const disabledSources = evidence.disabled_sources ?? []
  const titleSimilarity =
    typeof matchFeatures.title_similarity === 'number'
      ? Math.round(matchFeatures.title_similarity * 100)
      : null
  const authorOverlap =
    typeof matchFeatures.author_overlap === 'number'
      ? Math.round(matchFeatures.author_overlap * 100)
      : null

  return (
    <div className="crawler-evidence">
      <div className="d-flex flex-wrap align-items-center gap-2">
        <span className="badge bg-gradient-secondary">
          {verification.status} · {Math.round(verification.confidence * 100)}%
        </span>
        <span className="evidence-chip">Searched: {searchedSources.join(', ')}</span>
        <span className="evidence-chip">
          Indexed: {indexedSources.length ? indexedSources.join(', ') : 'none'}
        </span>
      </div>
      <div className="d-flex flex-wrap gap-2 mt-2">
        <span className={`evidence-chip ${matchFeatures.doi_match ? 'evidence-chip-ok' : ''}`}>
          DOI {matchFeatures.doi_match ? 'match' : 'not matched'}
        </span>
        {titleSimilarity !== null && (
          <span className="evidence-chip">Title {titleSimilarity}%</span>
        )}
        {authorOverlap !== null && (
          <span className="evidence-chip">Author {authorOverlap}%</span>
        )}
        <span
          className={`evidence-chip ${
            matchFeatures.publication_year_match ? 'evidence-chip-ok' : ''
          } ${matchFeatures.publication_year_conflict ? 'evidence-chip-risk' : ''}`}
        >
          Year{' '}
          {matchFeatures.publication_year_conflict
            ? 'conflict'
            : matchFeatures.publication_year_match
              ? 'match'
              : 'not matched'}
        </span>
      </div>
      {disabledSources.length > 0 && (
        <p className="text-xs text-secondary mt-2 mb-0">
          Planned sources not checked: {disabledSources.map((source) => source.source).join(', ')}.
        </p>
      )}
      <p className="text-xs text-secondary mt-2 mb-0">{verification.match_explanation}</p>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-box">
      <p className="text-xs text-secondary mb-1">{label}</p>
      <p className="h6 mb-0">{value}</p>
    </div>
  )
}

function PageIntro({
  eyebrow,
  title,
  copy,
}: {
  eyebrow: string
  title: string
  copy: string
}) {
  return (
    <div className="page-intro">
      <div>
        <p className="text-xs text-uppercase font-weight-bold text-secondary mb-1">
          {eyebrow}
        </p>
        <h2 className="h3 mb-1">{title}</h2>
        <p className="text-sm text-secondary mb-0">{copy}</p>
      </div>
    </div>
  )
}

function SupervisorDashboardPanel(props: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
}) {
  return (
    <div className="card mt-4">
      <div className="card-header card-heading">
        <h2 className="h5">Supervisor Analytics</h2>
      </div>
      <div className="card-body">
        <input
          className="form-control mb-3"
          placeholder="Supervisor ID"
          value={props.dashboardSupervisorId}
          onChange={(event) => props.setDashboardSupervisorId(event.target.value)}
        />
        <button className="btn btn-outline-dark btn-sm" onClick={props.onLoadDashboard} disabled={props.isLoadingDashboard}>
          {props.isLoadingDashboard ? 'Loading...' : 'Load dashboard'}
        </button>
        {props.supervisorDashboard && (
          <div className="mt-3">
            <Metric
              label="Assigned submissions"
              value={String(props.supervisorDashboard.assigned_submission_count)}
            />
            <Metric
              label="Pending review"
              value={String(props.supervisorDashboard.pending_review_count)}
            />
          </div>
        )}
      </div>
    </div>
  )
}

function AdminPage({
  session,
  assignmentForm,
  setAssignmentForm,
  isAssigningSupervisor,
  onAssignStudentSupervisor,
}: {
  session: AuthSession
  assignmentForm: AssignmentFormState
  setAssignmentForm: (form: AssignmentFormState) => void
  isAssigningSupervisor: boolean
  onAssignStudentSupervisor: (event: FormEvent<HTMLFormElement>) => void
}) {
  const matrix = [
    ['Student', 'Submission upload, analysis run, feedback view'],
    ['Supervisor', 'Queue review, expert decisions, supervisor dashboard'],
    ['Admin', 'Role and permission governance, settings, audit views'],
    ['Examiner', 'Read-only evidence inspection and rubric review'],
    ['Programme Coordinator', 'Programme reports and workload visibility'],
  ]

  return (
    <>
    <PageIntro
      eyebrow="Admin workspace"
      title="Govern access and auditability"
      copy="Manage role boundaries, assign students to supervisors, and keep supervision accountable before submissions begin."
    />
    <div className="row g-4">
      <div className="col-lg-8">
        <div className="card">
          <div className="card-header card-heading">
            <h2 className="h5">Role and Permission Matrix</h2>
          </div>
          <div className="table-responsive">
            <table className="table align-items-center mb-0">
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Access</th>
                </tr>
              </thead>
              <tbody>
                {matrix.map(([role, access]) => (
                  <tr key={role}>
                    <td className="text-sm font-weight-bold">{role}</td>
                    <td className="text-sm text-secondary">{access}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <div className="col-lg-4">
        <div className="card">
          <div className="card-body">
            <h2 className="h5">Admin Session</h2>
            <p className="text-sm text-secondary mb-3">{session.user.email}</p>
            <div className="d-flex flex-wrap gap-2">
              {session.permissions.map((permission) => (
                <span className="badge bg-gradient-secondary" key={permission}>
                  {formatPermission(permission)}
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="card mt-4">
          <div className="card-header card-heading">
            <h2 className="h5">Assign Supervisor</h2>
          </div>
          <div className="card-body">
            <form onSubmit={onAssignStudentSupervisor}>
              <label className="form-label">Student username</label>
              <input
                className="form-control mb-3"
                value={assignmentForm.student_username}
                onChange={(event) =>
                  setAssignmentForm({
                    ...assignmentForm,
                    student_username: event.target.value,
                  })
                }
              />
              <label className="form-label">Supervisor username</label>
              <input
                className="form-control mb-3"
                value={assignmentForm.supervisor_username}
                onChange={(event) =>
                  setAssignmentForm({
                    ...assignmentForm,
                    supervisor_username: event.target.value,
                  })
                }
              />
              <button
                className="btn bg-gradient-primary mb-0 w-100"
                disabled={isAssigningSupervisor}
              >
                {isAssigningSupervisor ? 'Assigning...' : 'Assign student'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
    </>
  )
}

function ExaminerPage(props: {
  reviewQueue: ReviewQueueSummary[]
  reviewDetail: ReviewQueueDetail | null
  isLoadingQueue: boolean
  onRefreshQueue: () => void
  onOpenReview: (itemId: string) => void
}) {
  return (
    <>
    <PageIntro
      eyebrow="Examiner workspace"
      title="Inspect evidence read-only"
      copy="Review routed evidence, risk levels, verification confidence, and rubric outcomes without recording final decisions."
    />
    <div className="row g-4">
      <div className="col-lg-4">
        <ReviewQueueList
          items={props.reviewQueue}
          isLoading={props.isLoadingQueue}
          onRefresh={props.onRefreshQueue}
          onOpen={props.onOpenReview}
        />
      </div>
      <div className="col-lg-8">
        <ReviewDetailPanel
          canDecide={false}
          reviewDetail={props.reviewDetail}
          decisionForm={initialDecisionForm}
          setDecisionForm={() => undefined}
          isSubmittingDecision={false}
          onSubmitDecision={() => undefined}
        />
      </div>
    </div>
    </>
  )
}

function CoordinatorPage(props: {
  supervisorDashboard: SupervisorDashboard | null
  dashboardSupervisorId: string
  setDashboardSupervisorId: (id: string) => void
  isLoadingDashboard: boolean
  onLoadDashboard: () => void
}) {
  return (
    <>
    <PageIntro
      eyebrow="Coordinator workspace"
      title="Monitor programme review health"
      copy="Track review workload and risk trends while leaving academic decisions with authorized reviewers."
    />
    <div className="row g-4">
      <div className="col-lg-5">
        <SupervisorDashboardPanel {...props} />
      </div>
      <div className="col-lg-7">
        <div className="card">
          <div className="card-header pb-0">
            <h2 className="h5">Programme Oversight</h2>
          </div>
          <div className="card-body">
            <p className="text-sm text-secondary">
              Coordinators can monitor workload and audit coverage without making
              academic decisions on flagged submissions.
            </p>
            {props.supervisorDashboard ? (
              <div className="row g-3">
                <div className="col-md-4">
                  <Metric
                    label="High risk"
                    value={String(
                      props.supervisorDashboard.risk_trends.find(
                        (item) => item.label === 'high',
                      )?.count ?? 0,
                    )}
                  />
                </div>
                <div className="col-md-4">
                  <Metric
                    label="Medium risk"
                    value={String(
                      props.supervisorDashboard.risk_trends.find(
                        (item) => item.label === 'medium',
                      )?.count ?? 0,
                    )}
                  />
                </div>
                <div className="col-md-4">
                  <Metric
                    label="Low risk"
                    value={String(
                      props.supervisorDashboard.risk_trends.find(
                        (item) => item.label === 'low',
                      )?.count ?? 0,
                    )}
                  />
                </div>
              </div>
            ) : (
              <p className="text-sm mb-0">Load a supervisor dashboard to inspect programme signals.</p>
            )}
          </div>
        </div>
      </div>
    </div>
    </>
  )
}

export default App
