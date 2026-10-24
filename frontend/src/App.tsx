import { Suspense, lazy, useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'

import { login, type AuthSession, type UserRole } from './api/auth'
import { fetchStudentFeedback, type StudentFeedbackDetail } from './api/feedback'
import { fetchThesisKnowledgeGraph, type ThesisKnowledgeGraph } from './api/secondBrain'
import {
  fetchMarkdownPaperContent,
  fetchMarkdownPapers,
  markdownPaperPdfUrl,
  type MarkdownPaperSummary,
} from './api/markdownPapers'
import {
  fetchReviewQueue,
  fetchReviewQueueDetail,
  submitExpertDecision,
  type ExpertDecisionPayload,
  type ReviewQueueDetail,
  type ReviewQueueSummary,
} from './api/review'
import { fetchVersionComparison, type VersionComparison } from './api/versions'
import {
  analyzeSubmission,
  analyzeSubmissionClaims,
  convertThesisVersionMarkdown,
  createSubmission,
  fetchSubmissionAnalysis,
  fetchThesisVersionMarkdown,
  runAIVerification,
  scoreSubmission,
  type ParsedDocumentDetail,
  type ClaimAnalysisRun,
  type ScoringResult,
  type SubmissionDetail,
  type VerificationRunResult,
  uploadThesisVersion,
  verifySubmissionReferences,
} from './api/submissions'
import {
  fetchAssignedSupervisors,
  fetchStudentSubmissions,
  type AssignedSupervisor,
} from './api/students'
import {
  fetchEvidenceWorkspace,
  fetchSupervisorDashboard,
  fetchSupervisorSubmissions,
  type EvidenceWorkspace,
  type SupervisorDashboard,
} from './api/supervisors'
import { getRoleOption, roleLabels } from './constants/roles'
import { statusClasses } from './constants/status'
import { useHealthCheck } from './hooks/useHealthCheck'
import { createNavigationItem, fetchNavigationItems, updateNavigationItem, type NavigationItem, type NavigationItemInput } from './api/navigation'
import { ProjectLogo } from './components/ProjectLogo'
import { NavigationIcon } from './components/NavigationIcon'
import { AppFooter } from './components/AppFooter'
import { LoginPage } from './pages/LoginPage'
import {
  initialDecisionForm,
  initialForm,
  type DecisionFormState,
  type FormState,
  type PageKey,
} from './types'

const MarkdownDocument = lazy(() =>
  import('./components/MarkdownDocument').then((module) => ({ default: module.MarkdownDocument })),
)
// Each workspace is its own chunk: a student never downloads the supervisor,
// admin or Second Brain screens.
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((module) => ({ default: module.DashboardPage })))
const StudentPage = lazy(() => import('./pages/StudentPage').then((module) => ({ default: module.StudentPage })))
const SupervisorPage = lazy(() => import('./pages/SupervisorPage').then((module) => ({ default: module.SupervisorPage })))
const AdminPage = lazy(() => import('./pages/AdminPage').then((module) => ({ default: module.AdminPage })))
const ExaminerPage = lazy(() => import('./pages/ExaminerPage').then((module) => ({ default: module.ExaminerPage })))
const CoordinatorPage = lazy(() => import('./pages/CoordinatorPage').then((module) => ({ default: module.CoordinatorPage })))
const MenuManagementPage = lazy(() => import('./pages/MenuManagementPage').then((module) => ({ default: module.MenuManagementPage })))
const ResearchPapersPage = lazy(() => import('./pages/ResearchPapersPage').then((module) => ({ default: module.ResearchPapersPage })))
const SecondBrainPage = lazy(() => import('./pages/SecondBrainPage').then((module) => ({ default: module.SecondBrainPage })))

function App() {
  const [session, setSession] = useState<AuthSession | null>(null)
  const [activePage, setActivePage] = useState<PageKey>('dashboard')
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(
    /* A narrow screen opens on the content, not on the menu — below 900px the
       sidebar is an off-canvas drawer, so "collapsed" is the resting state. */
    () => typeof window !== 'undefined' && window.matchMedia('(max-width: 900px)').matches,
  )
  const [navigationItems, setNavigationItems] = useState<NavigationItem[]>([])
  const [allNavigationItems, setAllNavigationItems] = useState<NavigationItem[]>([])
  const [isLoadingNavigation, setIsLoadingNavigation] = useState(false)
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
  const [claimAnalysis, setClaimAnalysis] = useState<ClaimAnalysisRun | null>(null)
  const [scoringResult, setScoringResult] = useState<ScoringResult | null>(null)
  const [reviewQueue, setReviewQueue] = useState<ReviewQueueSummary[]>([])
  const [reviewDetail, setReviewDetail] = useState<ReviewQueueDetail | null>(null)
  const [studentFeedback, setStudentFeedback] = useState<StudentFeedbackDetail[]>([])
  const [verificationRun, setVerificationRun] = useState<VerificationRunResult | null>(null)
  const [assignedSupervisors, setAssignedSupervisors] = useState<AssignedSupervisor[]>([])
  const [supervisorDashboard, setSupervisorDashboard] = useState<SupervisorDashboard | null>(
    null,
  )
  const [evidenceWorkspace, setEvidenceWorkspace] = useState<EvidenceWorkspace | null>(null)
  const [thesisKnowledgeGraph, setThesisKnowledgeGraph] = useState<ThesisKnowledgeGraph | null>(null)
  const [dashboardSupervisorId, setDashboardSupervisorId] = useState('')
  const [decisionForm, setDecisionForm] = useState<DecisionFormState>(initialDecisionForm)
  /* What the latest revision changed. Derived server-side on read, so this holds
     no state of its own beyond the last response. */
  const [versionComparison, setVersionComparison] = useState<VersionComparison | null>(null)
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
  const [isLoadingEvidenceWorkspace, setIsLoadingEvidenceWorkspace] = useState(false)
  const [isLoadingThesisKnowledgeGraph, setIsLoadingThesisKnowledgeGraph] = useState(false)
  const [isLoadingDashboard, setIsLoadingDashboard] = useState(false)
  const [markdownPapers, setMarkdownPapers] = useState<MarkdownPaperSummary[]>([])
  const [isLoadingMarkdownPapers, setIsLoadingMarkdownPapers] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [markdownPreview, setMarkdownPreview] = useState<{
    title: string
    content: string
    // Set only for research papers whose original PDF exists in the vault.
    paperId?: string
  } | null>(null)
  const [previewMode, setPreviewMode] = useState<'pdf' | 'markdown'>('pdf')

  const permissions = useMemo(() => new Set(session?.permissions ?? []), [session])
  const can = useCallback((permission: string) => permissions.has(permission), [permissions])

  const navItems = useMemo(
    () => navigationItems.filter((item) => !item.permission || can(item.permission)),
    [can, navigationItems],
  )

  /* The initial value above is only correct for the width the app loaded at.
     Crossing the 900px line changes what the sidebar *is* — a drawer below it,
     a persistent rail above — so the resting state has to follow the viewport,
     otherwise a window that starts narrow keeps an off-canvas drawer collapsed
     over a desktop layout. */
  useEffect(() => {
    const narrow = window.matchMedia('(max-width: 900px)')
    /* Reconcile on mount as well as on resize: the initial state was decided
       at the width the app loaded at, which is not necessarily the width it is
       being looked at. React bails out when the value is unchanged, so running
       this on every resize event costs nothing. */
    const sync = () => setIsSidebarCollapsed(narrow.matches)
    sync()
    window.addEventListener('resize', sync)
    return () => window.removeEventListener('resize', sync)
  }, [])

  /* The dashboard's "next move" button sends the reader to the screen where
     that move actually happens — the role's own workspace, which is the first
     nav entry that is not the dashboard itself. */
  const workspaceItem = useMemo(
    () => navItems.find((item) => item.page_key !== 'dashboard') ?? null,
    [navItems],
  )

  const navigateTo = useCallback((item: NavigationItem, replace = false) => {
    setActivePage(item.page_key as PageKey)
    if (window.matchMedia('(max-width: 900px)').matches) setIsSidebarCollapsed(true)
    window.history[replace ? 'replaceState' : 'pushState']({ pageKey: item.page_key }, '', item.route)
  }, [])

  const loadNavigation = useCallback(async (role: UserRole, includeInactive = false) => {
    setIsLoadingNavigation(true)
    try {
      const items = await fetchNavigationItems(includeInactive ? undefined : role, includeInactive)
      if (includeInactive) setAllNavigationItems(items)
      else setNavigationItems(items)
      return items
    } finally {
      setIsLoadingNavigation(false)
    }
  }, [])

  useEffect(() => {
    if (!session || navigationItems.length === 0) return
    const syncFromUrl = () => {
      const item = navigationItems.find((candidate) => candidate.route === window.location.pathname)
      if (item && (!item.permission || can(item.permission))) setActivePage(item.page_key as PageKey)
    }
    syncFromUrl()
    window.addEventListener('popstate', syncFromUrl)
    return () => window.removeEventListener('popstate', syncFromUrl)
  }, [can, navigationItems, session])

  useEffect(() => {
    if (activePage === 'menu-management' && can('settings:manage')) void handleLoadAllNavigation()
    if (activePage === 'research-papers' && can('research_library:view')) void handleLoadMarkdownPapers()
    // Loading is keyed to entering the management screen; refreshes are explicit.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activePage])

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsLoggingIn(true)
    setMessage(null)
    try {
      const authSession = await login(loginUsername, loginPassword)
      setSession(authSession)
      const menus = await loadNavigation(authSession.user.role)
      const requested = menus.find((item) => item.route === window.location.pathname)
      const landing = requested ?? menus.find((item) => item.page_key === authSession.landing_page) ?? menus[0]
      if (landing) navigateTo(landing, true)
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
        await handleLoadFeedback(authSession.user.id, false)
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

  /* Returns whether the submission was actually created: the new-submission
     modal closes on success and stays open — with the entered values intact —
     when the backend rejects it. */
  async function handleCreateSubmission(event: FormEvent<HTMLFormElement>): Promise<boolean> {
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
      setClaimAnalysis(null)
      setScoringResult(null)
      setStudentFeedback([])
      setDashboardSupervisorId(created.supervisor_id ?? '')
      setMessage('Submission created. Upload a thesis draft to create version 1.')
      return true
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Submission failed')
      return false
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
      setClaimAnalysis(null)
      setScoringResult(null)
      setVerificationRun(null)
      setSelectedFile(null)
      setMessage('Thesis version uploaded successfully.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Upload failed')
    } finally {
      setIsUploading(false)
    }
  }

  /* Stage 02 of the cycle as one action. The per-stage handlers below stay for
     re-running a single step; this is the one a student is meant to press. */
  async function handleRunVerification() {
    if (!submission) return
    setIsAnalyzing(true)
    setMessage('AI verification running: parsing, reference checks, and claim analysis.')
    try {
      const run = await runAIVerification(submission.id)
      setVerificationRun(run)
      setLatestAnalysis(run.parsed_document)
      setClaimAnalysis(run.claim_analysis)
      setScoringResult(run.scoring)
      await handleLoadStudentSubmissions()
      const flagged = run.summary.references_likely_fabricated
      setMessage(
        run.stages_failed.length > 0
          ? 'AI verification finished with gaps. Some checks did not run, so a supervisor must review this draft.'
          : flagged > 0
            ? `AI verification complete. ${flagged} reference${flagged === 1 ? '' : 's'} may not exist — your supervisor will review them.`
            : `AI verification complete. ${run.summary.references_total} references and ${run.summary.claims_total} claims checked.`,
      )
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'AI verification failed')
    } finally {
      setIsAnalyzing(false)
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

  async function handleAnalyzeClaims() {
    if (!submission) return
    setMessage('Claim and evidence analysis is running locally.')
    try {
      const result = await analyzeSubmissionClaims(submission.id)
      setClaimAnalysis(result)
      setScoringResult(null)
      setMessage(`Claim analysis complete: ${result.claim_count} claims, ${result.review_required_count} requiring human review.`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Claim analysis failed')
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

  /* Loaded whenever a submission comes into focus, on either side of the
     review. A repeated issue only exists across versions, so it cannot be read
     off the draft in front of you. */
  async function loadVersionComparison(submissionId: string) {
    try {
      setVersionComparison(await fetchVersionComparison(submissionId))
    } catch {
      // A comparison is supporting context, not the task. Failing to load it
      // must not take down the page the reviewer came for.
      setVersionComparison(null)
    }
  }

  /* Keep the comparison in step with whichever submission is in focus. An
     effect rather than a call at each setSubmission site: the submission is set
     from six places, and one of them forgetting would leave a stale comparison
     on screen describing a different thesis.

     `cancelled` matters here: switching submissions quickly starts two requests,
     and without it the slower one can land last and show the wrong thesis's
     comparison. */
  const focusedSubmissionId = submission?.id ?? null
  useEffect(() => {
    let cancelled = false
    void (async () => {
      if (!focusedSubmissionId) {
        if (!cancelled) setVersionComparison(null)
        return
      }
      try {
        const comparison = await fetchVersionComparison(focusedSubmissionId)
        if (!cancelled) setVersionComparison(comparison)
      } catch {
        if (!cancelled) setVersionComparison(null)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [focusedSubmissionId])

  async function handleOpenReview(itemId: string) {
    setMessage(null)
    try {
      const detail = await fetchReviewQueueDetail(itemId)
      setReviewDetail(detail)
      void loadVersionComparison(detail.item.submission_id)
      if (session?.user.role === 'examiner') void handleOpenThesisKnowledgeGraph(detail.item.submission_id)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Review detail failed')
    }
  }

  async function handleOpenThesisKnowledgeGraph(submissionId: string) {
    setIsLoadingThesisKnowledgeGraph(true)
    setThesisKnowledgeGraph(null)
    try {
      const graph = await fetchThesisKnowledgeGraph(submissionId)
      setThesisKnowledgeGraph(graph)
      setMessage('Thesis relationship graph loaded.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Thesis relationship graph failed')
    } finally {
      setIsLoadingThesisKnowledgeGraph(false)
    }
  }


  async function handleLoadMarkdownPapers() {
    setIsLoadingMarkdownPapers(true)
    try {
      setMarkdownPapers(await fetchMarkdownPapers())
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Research-paper collection failed to load')
    } finally {
      setIsLoadingMarkdownPapers(false)
    }
  }

  async function handleOpenMarkdownPaper(paper: MarkdownPaperSummary) {
    try {
      setMarkdownPreview({
        title: paper.title,
        content: await fetchMarkdownPaperContent(paper.id),
        paperId: paper.pdf_available ? paper.id : undefined,
      })
      // The original is the authoritative copy; the Markdown is a conversion.
      setPreviewMode(paper.pdf_available ? 'pdf' : 'markdown')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Paper failed to open')
    }
  }




  /* Used after a rubric correction: the panel writes through its own call, so
     the open case has to be re-read for the new figure to appear. */
  async function handleReloadReviewDetail() {
    if (!reviewDetail) return
    try {
      setReviewDetail(await fetchReviewQueueDetail(reviewDetail.item.id))
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Could not reload the case')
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
        reference_verdicts: Object.entries(decisionForm.referenceVerdicts).map(
          ([reference_id, verdict]) => ({ reference_id, verdict }),
        ),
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

  /* Feedback is loaded per student, not per submission, so one call populates
     the review-round count for every row in the student's ledger. `announce`
     is off for the automatic load at sign-in — a status banner nobody asked
     for is noise. */
  async function handleLoadFeedback(
    studentId = submission?.student_id ?? session?.user.id,
    announce = true,
  ) {
    if (!studentId) {
      setMessage('Create or load a student submission before requesting feedback.')
      return
    }
    setIsLoadingFeedback(true)
    try {
      const feedback = await fetchStudentFeedback(studentId)
      setStudentFeedback(feedback)
      if (announce) {
        setMessage(
          feedback.length > 0
            ? 'Student feedback loaded.'
            : 'No feedback has been recorded for this student yet.',
        )
      }
    } catch (error) {
      if (announce) {
        setMessage(error instanceof Error ? error.message : 'Feedback load failed')
      }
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

  async function handleOpenEvidenceWorkspace(submissionId: string) {
    if (!session?.user.id) return
    setIsLoadingEvidenceWorkspace(true)
    setEvidenceWorkspace(null)
    try {
      const workspace = await fetchEvidenceWorkspace(session.user.id, submissionId)
      setEvidenceWorkspace(workspace)
      setMessage('Evidence workspace loaded.')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Evidence workspace load failed')
    } finally {
      setIsLoadingEvidenceWorkspace(false)
    }
  }

  async function handleLoadDashboard() {
    const ownId = session?.user.role === 'supervisor' ? session.user.id : undefined
    const supervisorId = dashboardSupervisorId || ownId || submission?.supervisor_id
    if (!supervisorId) {
      setMessage('Enter a supervisor ID to load their record.')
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

  async function handleLoadAllNavigation() {
    try {
      await loadNavigation(session?.user.role ?? 'admin', true)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Menu loading failed')
    }
  }

  async function handleSaveNavigation(payload: NavigationItemInput, id?: string) {
    setMessage(null)
    try {
      if (id) await updateNavigationItem(id, payload)
      else await createNavigationItem(payload)
      await Promise.all([loadNavigation(session?.user.role ?? 'admin'), loadNavigation('admin', true)])
      setMessage(`Menu item ${id ? 'updated' : 'created'} successfully.`)
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Menu save failed')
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
  const currentNavigationItem = navItems.find((item) => item.page_key === activePage)

  return (
    <main className={`g-sidenav-show app-shell min-vh-100 ${isSidebarCollapsed ? 'sidebar-collapsed' : ''}`} onKeyDown={(event) => {
      if (event.key === 'Escape' && !isSidebarCollapsed && window.matchMedia('(max-width: 900px)').matches) {
        setIsSidebarCollapsed(true)
        document.getElementById('mobile-menu-toggle')?.focus()
      }
    }}>
      <a className="skip-link" href="#app-main">Skip to workspace</a>
      {!isSidebarCollapsed && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setIsSidebarCollapsed(true)} />}
      <aside id="primary-navigation" className="sidenav app-sidenav" aria-label="Primary navigation">
        <div className="sidenav-header">
          <div className="sidenav-brand">
            <ProjectLogo compact={isSidebarCollapsed} />
          </div>
        </div>
        {!isSidebarCollapsed && (
          <div className="sidebar-context">
            <p className="sidebar-context-label">Your workspace</p>
            <p className="sidebar-role">{roleLabels[session.user.role]}</p>
          </div>
        )}
        <div className="sidebar-navigation">
          {!isSidebarCollapsed && <p className="sidebar-section-label">Navigate</p>}
          <ul className="navbar-nav">
            {navItems.map((item) => (
              <li className="nav-item" key={item.id}>
                <button
                  type="button"
                  className={`nav-link text-white border-0 w-100 text-start ${
                    activePage === item.page_key ? 'active' : ''
                  }`}
                  onClick={() => navigateTo(item)}
                  title={isSidebarCollapsed ? item.label : undefined}
                  aria-label={isSidebarCollapsed ? item.label : undefined}
                  aria-current={activePage === item.page_key ? 'page' : undefined}
                >
                  <span className="nav-icon" aria-hidden="true"><NavigationIcon page={item.page_key} /></span>
                  {!isSidebarCollapsed && <span className="nav-link-text">{item.label}</span>}
                </button>
              </li>
            ))}
          </ul>
        </div>
        <button className="sidebar-toggle" type="button" onClick={() => setIsSidebarCollapsed((value) => !value)} aria-label={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}>
          <span aria-hidden="true">{isSidebarCollapsed ? '›' : '‹'}</span>{!isSidebarCollapsed && 'Collapse menu'}
        </button>
      </aside>

      <section id="app-main" className="main-content position-relative max-height-vh-100 h-100 border-radius-lg" tabIndex={-1}>
        <nav className="app-topbar">
          <div className="topbar-identity">
            <button id="mobile-menu-toggle" className="mobile-menu-button" type="button" onClick={() => setIsSidebarCollapsed((value) => !value)} aria-label="Toggle menu" aria-expanded={!isSidebarCollapsed} aria-controls="primary-navigation">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
            </button>
            <div>
              <p className="topbar-breadcrumb">{roleLabels[session.user.role]} <span aria-hidden> / </span> {currentNavigationItem?.label ?? 'Workspace'}</p>
              <h1 className="h5 mb-0">{currentNavigationItem?.label ?? 'Workspace'}</h1>
            </div>
          </div>
          <div className="topbar-actions">
              <span className={`${statusClasses[apiState.status]} topbar-status`}>{apiState.status}</span>
              <div className="topbar-user" aria-label={`Signed in as ${session.user.name}`}>
                <span className="topbar-avatar" aria-hidden>{session.user.name.slice(0, 1)}</span>
                <span className="topbar-user-copy">
                  <strong>{session.user.name}</strong>
                  <span>{roleLabels[session.user.role]}</span>
                </span>
              </div>
              <button
                className="topbar-signout"
                type="button"
                onClick={() => {
                  setSession(null)
                  setActivePage('dashboard')
                  window.history.replaceState({}, '', '/')
                  setLoginUsername(getRoleOption(loginRole).demoUsername)
                  setLoginPassword(getRoleOption(loginRole).demoPassword)
                }}
              >
                Sign out
              </button>
            </div>
        </nav>

        <div className="app-content">
          {message && (
            <div className="alert alert-info text-white shadow-sm" role="status">
              {message}
            </div>
          )}

          <Suspense fallback={<p className="text-[0.875rem] text-[var(--text-3)]">Loading…</p>}>
            {activePage === 'dashboard' && (
              <DashboardPage
                session={session}
                submission={submission}
                latestAnalysis={latestAnalysis}
                scoringResult={scoringResult}
                queueStats={queueStats}
                workspaceLabel={workspaceItem?.label.toLowerCase()}
                onOpenWorkspace={workspaceItem ? () => navigateTo(workspaceItem) : undefined}
              />
            )}

            {activePage === 'student' && can('submission:create') && (
              <StudentPage
                versionComparison={versionComparison}
                form={form}
                setForm={setForm}
                submission={submission}
                studentSubmissions={studentSubmissions}
                selectedFile={selectedFile}
                setSelectedFile={setSelectedFile}
                latestAnalysis={latestAnalysis}
                claimAnalysis={claimAnalysis}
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
                verificationRun={verificationRun}
                onRunVerification={handleRunVerification}
                onAnalyze={handleAnalyze}
                onRefreshAnalysis={handleRefreshAnalysis}
                onVerifyReferences={handleVerifyReferences}
                onAnalyzeClaims={handleAnalyzeClaims}
                onScoreAndRoute={handleScoreAndRoute}
                /* Called with no arguments on purpose: these handlers take an
                   optional student id first, and passing them straight to onClick
                   would hand them the click event as that id. */
                onLoadFeedback={() => void handleLoadFeedback()}
                onLoadAssignedSupervisors={() => void handleLoadAssignedSupervisors()}
                onLoadStudentSubmissions={() => void handleLoadStudentSubmissions()}
                onSelectSubmission={(next) => {
                  setSubmission(next)
                  setVerificationRun(null)
                }}
                onOpenMarkdown={handleOpenMarkdown}
                onConvertMarkdown={handleConvertMarkdown}
                thesisKnowledgeGraph={thesisKnowledgeGraph}
                isLoadingThesisKnowledgeGraph={isLoadingThesisKnowledgeGraph}
                onOpenThesisKnowledgeGraph={() => submission && handleOpenThesisKnowledgeGraph(submission.id)}
                onCloseThesisKnowledgeGraph={() => setThesisKnowledgeGraph(null)}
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
                dashboardMode={session.user.role === 'supervisor' ? 'self' : 'lookup'}
                setDashboardSupervisorId={setDashboardSupervisorId}
                isLoadingQueue={isLoadingQueue}
                isSubmittingDecision={isSubmittingDecision}
                isLoadingDashboard={isLoadingDashboard}
                isLoadingSupervisorSubmissions={isLoadingSupervisorSubmissions}
                evidenceWorkspace={evidenceWorkspace}
                isLoadingEvidenceWorkspace={isLoadingEvidenceWorkspace}
                onRefreshQueue={handleRefreshQueue}
                onOpenReview={handleOpenReview}
                onSubmitDecision={handleSubmitDecision}
                onReloadDetail={handleReloadReviewDetail}
                versionComparison={versionComparison}
                onLoadDashboard={handleLoadDashboard}
                onLoadSupervisorSubmissions={() => void handleLoadSupervisorSubmissions()}
                onOpenEvidenceWorkspace={handleOpenEvidenceWorkspace}
                onCloseEvidenceWorkspace={() => setEvidenceWorkspace(null)}
                thesisKnowledgeGraph={thesisKnowledgeGraph}
                isLoadingThesisKnowledgeGraph={isLoadingThesisKnowledgeGraph}
                onOpenThesisKnowledgeGraph={handleOpenThesisKnowledgeGraph}
                onCloseThesisKnowledgeGraph={() => setThesisKnowledgeGraph(null)}
              />
            )}

            {activePage === 'research-papers' && can('research_library:view') && (
              <ResearchPapersPage
                papers={markdownPapers}
                isLoading={isLoadingMarkdownPapers}
                onRefresh={handleLoadMarkdownPapers}
                onOpenPaper={handleOpenMarkdownPaper}
              />
            )}

            {activePage === 'second-brain' && can('research_library:view') && (
              <SecondBrainPage isAdmin={session?.user.role === 'admin'} />
            )}

            {activePage === 'admin' && can('users:manage') && (
              <AdminPage session={session} />
            )}

            {activePage === 'examiner' && can('rubric:view') && (
              <ExaminerPage
                reviewQueue={reviewQueue}
                reviewDetail={reviewDetail}
                onRefreshQueue={handleRefreshQueue}
                onOpenReview={handleOpenReview}
                isLoadingQueue={isLoadingQueue}
                thesisKnowledgeGraph={thesisKnowledgeGraph}
                isLoadingThesisKnowledgeGraph={isLoadingThesisKnowledgeGraph}
                onCloseThesisKnowledgeGraph={() => setThesisKnowledgeGraph(null)}
              />
            )}

            {activePage === 'coordinator' && can('reports:view') && (
              <CoordinatorPage
                supervisorDashboard={supervisorDashboard}
                dashboardSupervisorId={dashboardSupervisorId}
                dashboardMode={session.user.role === 'supervisor' ? 'self' : 'lookup'}
                setDashboardSupervisorId={setDashboardSupervisorId}
                isLoadingDashboard={isLoadingDashboard}
                onLoadDashboard={handleLoadDashboard}
              />
            )}
            {activePage === 'menu-management' && can('settings:manage') && (
              <MenuManagementPage items={allNavigationItems} isLoading={isLoadingNavigation} onSave={handleSaveNavigation} onRefresh={handleLoadAllNavigation} />
            )}
          </Suspense>
        </div>
        <AppFooter />
        {markdownPreview && (
          <div className="markdown-modal" role="dialog" aria-modal="true">
            <div className="markdown-modal-panel">
              <div className="markdown-modal-header">
                <div>
                  <p className="text-xs text-uppercase text-secondary font-weight-bold mb-1">
                    {markdownPreview.paperId && previewMode === 'pdf' ? 'Original paper' : 'Markdown review copy'}
                  </p>
                  <h2 className="h5 mb-0">{markdownPreview.title}</h2>
                </div>
                {markdownPreview.paperId && (
                  <div className="markdown-modal-actions">
                    <div className="markdown-modal-toggle" role="group" aria-label="Paper view">
                      {(['pdf', 'markdown'] as const).map((mode) => (
                        <button
                          key={mode}
                          type="button"
                          aria-pressed={previewMode === mode}
                          onClick={() => setPreviewMode(mode)}
                        >
                          {mode === 'pdf' ? 'PDF' : 'Markdown'}
                        </button>
                      ))}
                    </div>
                    <a
                      className="btn btn-outline-dark btn-sm mb-0"
                      href={markdownPaperPdfUrl(markdownPreview.paperId, true)}
                      download
                    >
                      Download PDF
                    </a>
                  </div>
                )}
                <button
                  className="btn btn-outline-dark btn-sm mb-0"
                  type="button"
                  onClick={() => setMarkdownPreview(null)}
                >
                  Close
                </button>
              </div>
              {markdownPreview.paperId && previewMode === 'pdf' ? (
                <iframe
                  className="markdown-modal-pdf"
                  src={markdownPaperPdfUrl(markdownPreview.paperId)}
                  title={`Original PDF: ${markdownPreview.title}`}
                />
              ) : (
                <article className="markdown-preview"><Suspense fallback={<p>Loading…</p>}><MarkdownDocument content={markdownPreview.content} /></Suspense></article>
              )}
            </div>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
