import { useState } from 'react'
import type { Dispatch, SetStateAction } from 'react'
import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { stageForSecondBrain, submitReviewComment, submitRubricOverride } from '../api/review'
import type { CheckCoverage, CouncilDeliberation, DoiResolution, ReferenceCrawlRecommendation, ReviewComment, SecondBrainStaging, VenueArticle, VenueCheck } from '../api/review'
import type { ReferenceDetail } from '../api/submissions'
import type { ExpertDecisionPayload, ReviewQueueDetail } from '../api/review'
import type { DecisionFormState } from '../types'
import { EmptyState } from './EmptyState'
import { EvidencePacketModal } from './EvidencePacketModal'
import { StatTile } from './StatTile'
import { VerificationEvidenceSummary } from './VerificationEvidenceSummary'

const VERDICT_OPTIONS = [
  { value: 'agree', label: 'Agree', hint: 'The automated check got this right' },
  { value: 'disagree', label: 'Disagree', hint: 'The automated check got this wrong' },
  { value: 'unsure', label: 'Unsure', hint: 'Not settled either way' },
] as const

/**
 * Records what the supervisor makes of one automated reference assertion.
 *
 * This is the only place the system learns whether a flag was right. The AI
 * judges per reference and the decision below is per submission, so without
 * these the two can never be compared and detection rate, false-positive rate,
 * and AI/expert agreement stay uncomputable.
 *
 * Deliberately optional and unset by default: leaving a reference unjudged must
 * stay distinguishable from agreeing with it.
 */
function ReferenceVerdictControl(props: {
  referenceId: string
  selected: 'agree' | 'disagree' | 'unsure' | undefined
  onSelect: (verdict: 'agree' | 'disagree' | 'unsure' | undefined) => void
}) {
  return (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      <span className="font-[var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
        Was this right?
      </span>
      <div
        className="inline-flex gap-1 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] p-[0.2rem]"
        role="group"
        aria-label="Supervisor verdict on this reference check"
      >
        {VERDICT_OPTIONS.map((option) => {
          const isSelected = props.selected === option.value
          return (
            <button
              key={option.value}
              type="button"
              title={option.hint}
              aria-pressed={isSelected}
              className={`min-h-[32px] rounded-[6px] border-0 px-2.5 py-1 text-xs font-medium transition-colors ${
                isSelected
                  ? 'bg-[var(--surface)] text-[var(--text)] shadow-[var(--shadow-1)]'
                  : 'bg-transparent text-[var(--text-2)] hover:text-[var(--text)]'
              }`}
              /* Clicking the selected verdict clears it, so a mis-click can be
                 undone back to "not judged" rather than only to another verdict. */
              onClick={() => props.onSelect(isSelected ? undefined : option.value)}
            >
              {option.label}
            </button>
          )
        })}
      </div>
    </div>
  )
}

/**
 * States which automated checks did not run on this draft.
 *
 * The system's core safety property is that an unrun check stays visible rather
 * than passing as clean. That has always held in the stored data - a failed
 * fabrication check records `ai_plausibility_unavailable` - and was invisible on
 * the one screen where the academic judgement is actually made.
 *
 * Renders nothing when every check ran: a banner that is always present is a
 * banner nobody reads.
 */
function CheckCoverageBanner({ coverage }: { coverage: CheckCoverage | null }) {
  if (!coverage) return null

  const missing = coverage.fabrication_check_missing_count
  const warnings: string[] = []

  if (missing > 0) {
    warnings.push(
      `${missing} unconfirmed reference${missing === 1 ? '' : 's'} ${missing === 1 ? 'was' : 'were'} not checked for fabrication. Verify ${missing === 1 ? 'it' : 'them'} manually.`,
    )
  }
  // Three states, three sentences. A single "not configured" line told the
  // supervisor the same thing whether the check had been switched off on
  // purpose or the deployment was broken — and only one of those is a fault
  // somebody needs to go and fix.
  if (coverage.ai_provider_state === 'disabled') {
    warnings.push(
      'AI verification is switched off in admin settings, so no source was checked for fabrication.',
    )
  }
  if (coverage.ai_provider_state === 'unavailable') {
    warnings.push(
      'AI verification is switched on but the Claude CLI could not be found on the server, so the fabrication check cannot run. This is a deployment problem, not a setting.',
    )
  }
  if (!coverage.vault_attached) {
    warnings.push(
      'The research vault is not attached, so claim grounding had no evidence to draw on.',
    )
  }

  if (warnings.length === 0) return null

  return (
    <div
      className="mb-4 rounded-[var(--r-md)] border border-[var(--caution-line)] bg-[var(--caution-bg)] p-3"
      role="status"
    >
      <p className="mb-1 font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--caution)]">
        Checks that did not run
      </p>
      <ul className="mb-0 flex flex-col gap-1">
        {warnings.map((warning) => (
          <li className="text-sm text-[var(--text)]" key={warning}>
            {warning}
          </li>
        ))}
      </ul>
    </div>
  )
}

const STAGING_LABEL: Record<SecondBrainStaging['status'], string> = {
  staged: 'Staged for the Second Brain - waiting for the vault import',
  imported: 'In the Second Brain',
  rejected: 'Rejected by the vault import',
}

/** Supervisor approval that hands a paper to the Second Brain vault.
 *
 * VERILEARN only stages the PDF and a manifest; the vault's own tooling
 * imports and validates it. Offered only when a lawful open-access copy was
 * found - a paywalled article goes through the library instead.
 */
function SecondBrainStagingControl({
  submissionId,
  recommendation,
}: {
  submissionId: string
  recommendation: ReferenceCrawlRecommendation
}) {
  const [staged, setStaged] = useState<SecondBrainStaging | null>(recommendation.second_brain_staging)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (staged) {
    const result = staged.import_result_json
    return (
      <div className="mt-2 text-xs">
        <p className="mb-0 font-semibold text-[var(--text)]">
          {STAGING_LABEL[staged.status]}
          {staged.license ? <span className="font-normal text-[var(--text-3)]"> · {staged.license}</span> : null}
        </p>
        {result && result.status !== 'imported' && (
          <p className="mb-0 mt-1 text-[var(--caution)]">
            Vault import {result.status === 'failed' ? 'failed and will be retried' : 'rejected'}: {result.reason}
          </p>
        )}
        {result?.status === 'imported' && (
          <p className="mb-0 mt-1 text-[var(--text-3)]">
            {result.reason}
            {result.paper_note ? ` · ${result.paper_note}` : ''}
            {result.validation_passed === false ? ' · vault validation reported problems' : ''}
          </p>
        )}
      </div>
    )
  }
  if (!recommendation.candidate_doi || !recommendation.candidate_full_text_url) {
    return (
      <p className="mb-0 mt-2 text-xs text-[var(--text-3)]">
        No open-access copy found, so it cannot be added to the Second Brain from here. Obtain it through the library.
      </p>
    )
  }
  return (
    <div className="mt-2">
      <button
        type="button"
        className="btn btn-outline-dark btn-sm mb-0"
        disabled={busy}
        onClick={async () => {
          setBusy(true)
          setError(null)
          try {
            setStaged(await stageForSecondBrain(submissionId, recommendation.reference_id))
          } catch (caught) {
            setError(caught instanceof Error ? caught.message : 'Could not stage this paper.')
          } finally {
            setBusy(false)
          }
        }}
      >
        {busy ? 'Downloading…' : 'Add to Second Brain'}
      </button>
      <span className="ml-2 text-xs text-[var(--text-3)]">
        {recommendation.candidate_license ? `Licence: ${recommendation.candidate_license}. ` : ''}
        Downloads the open-access PDF for the vault to import.
      </span>
      {error && <p className="mb-0 mt-1 text-xs text-[var(--conflict)]" role="alert">{error}</p>}
    </div>
  )
}

function CrawlRecommendationSection({
  submissionId,
  recommendations,
  references,
}: {
  submissionId: string
  recommendations: ReferenceCrawlRecommendation[]
  references: ReferenceDetail[]
}) {
  if (recommendations.length === 0) return null
  const referenceById = new Map(references.map((reference) => [reference.id, reference]))
  /* The same bibliography can occur in more than one retained analysis record.
     Show one readable research task, while retaining the occurrence count for
     auditability instead of asking a supervisor to scan identical cards. */
  const grouped = Array.from(
    recommendations.reduce((groups, recommendation) => {
      const reference = referenceById.get(recommendation.reference_id)
      const title = recommendation.submitted_title ?? reference?.title ?? reference?.raw_text ?? 'Untitled reference'
      const key = `${recommendation.bibliography_index ?? ''}:${title.trim().toLowerCase()}`
      const group = groups.get(key) ?? { recommendation, reference, title, occurrences: 0 }
      group.occurrences += 1
      groups.set(key, group)
      return groups
    }, new Map<string, { recommendation: ReferenceCrawlRecommendation; reference: ReferenceDetail | undefined; title: string; occurrences: number }>()),
  ).map(([, group]) => group)
  const strongMatches = grouped.filter(({ recommendation }) => recommendation.status === 'candidate_found').length
  return (
    <section className="mt-4 rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface-sunken)] p-3" aria-labelledby="crawl-recommendations-heading">
      <h3 className="h6" id="crawl-recommendations-heading">Reference crawl suggestions</h3>
      <p className="mb-3 text-xs text-[var(--text-2)]">
        {grouped.length} unique reference{grouped.length === 1 ? '' : 's'} searched across public academic indexes · {strongMatches} strong match{strongMatches === 1 ? '' : 'es'} found. These are research leads for supervisor review, not automatic additions to the project library or Second Brain.
      </p>
      <div className="d-grid gap-2">
        {grouped.map(({ recommendation, reference, title, occurrences }) => {
          const submittedCitation = recommendation.submitted_raw_text ?? reference?.raw_text
          return (
            <div className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] p-3" key={`${recommendation.bibliography_index ?? ''}:${title}`}>
              <p className="mb-1 text-xs font-semibold text-[var(--text)]">
                {recommendation.bibliography_index !== null ? `[${recommendation.bibliography_index}] ` : ''}Submitted: {title}
              </p>
              {submittedCitation && <p className="mb-2 text-xs leading-relaxed text-[var(--text-2)]">{submittedCitation}</p>}
              <PaperLookupLinks title={title} citation={submittedCitation} recommendation={recommendation} />
              {recommendation.doi_resolution && <DoiResolutionNote resolution={recommendation.doi_resolution} />}
              <p className="mb-2 font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.08em] text-[var(--text-3)]">
                Public indexes · {recommendation.candidate_count_checked} records screened
                {occurrences > 1 ? ` · found in ${occurrences} retained analysis records` : ''}
              </p>
              {recommendation.status === 'candidate_found' ? (
                <>
                  <p className="mb-1 text-sm font-semibold text-[var(--text)]">Candidate: {recommendation.candidate_title}</p>
                  <p className="mb-0 text-xs text-[var(--text-2)]">
                    {recommendation.source_db} · {recommendation.candidate_year ?? 'year unavailable'} · match confidence {Math.round((recommendation.match_confidence ?? 0) * 100)}%
                    {recommendation.candidate_doi ? ` · DOI ${recommendation.candidate_doi}` : ''}
                  </p>
                  {recommendation.candidate_url && <a className="mt-2 inline-block text-xs" href={recommendation.candidate_url} target="_blank" rel="noreferrer">View public metadata record</a>}
                  {recommendation.candidate_full_text_url && (
                    <p className="mb-0 mt-1 text-xs">
                      <a href={recommendation.candidate_full_text_url} target="_blank" rel="noreferrer">Open full text</a>
                      {recommendation.candidate_copy_label && (
                        <span className={recommendation.candidate_copy_kind === 'author_uploaded' ? 'ml-1 text-[var(--caution)]' : 'ml-1 text-[var(--text-3)]'}>
                          · {recommendation.candidate_copy_label}
                        </span>
                      )}
                    </p>
                  )}
                  <SecondBrainStagingControl submissionId={submissionId} recommendation={recommendation} />
                </>
              ) : (
                <>
                  <p className="mb-1 text-xs text-[var(--caution)]">No reliable public metadata match was found. Keep this source in supervisor review.</p>
                  {recommendation.best_candidate_title && recommendation.best_match_confidence !== null && (
                    <p className="mb-1 text-xs text-[var(--text-2)]">
                      Closest result rejected (not the cited work):{' '}
                      {recommendation.best_candidate_url ? (
                        <a href={recommendation.best_candidate_url} target="_blank" rel="noopener noreferrer">{recommendation.best_candidate_title}</a>
                      ) : (
                        recommendation.best_candidate_title
                      )}{' '}
                      · {recommendation.best_candidate_source} · {Math.round(recommendation.best_match_confidence * 100)}% title similarity (72% required)
                      {recommendation.best_candidate_identity?.year_match === false &&
                        ` · published ${recommendation.best_candidate_year ?? 'in another year'}, not the cited year`}
                      {recommendation.best_candidate_identity?.author_match === false && ' · different first author'}
                    </p>
                  )}
                  {recommendation.venue_check && <VenueCheckNote check={recommendation.venue_check} />}
                  <p className="mb-0 text-xs text-[var(--text-3)]">Next step: ask the student for the DOI or original source, then check the publisher, library catalogue, or journal table of contents.</p>
                </>
              )}
            </div>
          )
        })}
      </div>
    </section>
  )
}

/* Triage order. A reviewer opening a 60-entry bibliography to find three
   flagged entries spends the scarcest resource in the system on scrolling, and
   review time per flagged submission is a stated success metric.

   Lower sorts first. The ordering is "what most needs a person": a source that
   may not exist, then metadata that contradicts itself, then an unchecked
   entry, then uncertainty, then the ones that checked out. */
function triageRank(reference: ReferenceDetail): number {
  const plausibility = reference.plausibility_assessment?.status
  const status = reference.latest_verification?.status
  const flags = reference.latest_verification?.uncertainty_flags ?? []

  if (plausibility === 'likely_fabricated') return 0
  if (status === 'conflict' || flags.includes('doi_conflict')) return 1
  if (!reference.latest_verification) return 2
  if (status === 'not_found') return 3
  if (status === 'uncertain' || status === 'lookup_failed') return 4
  if (flags.length > 0) return 5
  return 6
}

const RUBRIC_CRITERIA = [
  { key: 'existence_score', label: 'Existence' },
  { key: 'credibility_score', label: 'Credibility' },
  { key: 'relevance_score', label: 'Relevance' },
  { key: 'accuracy_score', label: 'Accuracy' },
] as const

/**
 * Lets a supervisor correct a rubric pre-score.
 *
 * The rubric prioritises and explains review work; it is never the final
 * academic mark. The engine's score stays on the record unchanged and the
 * correction is stored beside it, because the gap between the two is what makes
 * the rubric weights improvable later.
 *
 * It deliberately does not re-route the submission - a correction must not
 * become a side door to auto-approval.
 */
function RubricOverrideForm(props: {
  reviewQueueItemId: string
  engineScore: ReviewQueueDetail['rubric_score']
  onSaved: () => void
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [scores, setScores] = useState({
    existence_score: props.engineScore.existence_score,
    credibility_score: props.engineScore.credibility_score,
    relevance_score: props.engineScore.relevance_score,
    accuracy_score: props.engineScore.accuracy_score,
  })
  const [reason, setReason] = useState('')

  const total =
    scores.existence_score + scores.credibility_score + scores.relevance_score + scores.accuracy_score

  if (!isOpen) {
    return (
      <button
        className="btn btn-outline-dark btn-sm mb-0 mt-3"
        type="button"
        onClick={() => setIsOpen(true)}
      >
        Correct this score
      </button>
    )
  }

  return (
    <div className="mt-3 rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface-sunken)] p-4">
      <p className="text-xs text-[var(--text-2)]">
        The automated score stays on the record. Your correction is stored beside it, with your
        reason, and does not change the routing decision.
      </p>
      <div className="mt-3 grid gap-3 sm:grid-cols-4">
        {RUBRIC_CRITERIA.map((criterion) => (
          <label className="form-label" key={criterion.key} htmlFor={`override-${criterion.key}`}>
            {criterion.label}
            <input
              id={`override-${criterion.key}`}
              className="form-control"
              type="number"
              min={0}
              max={5}
              value={scores[criterion.key]}
              onChange={(event) =>
                setScores((current) => ({
                  ...current,
                  [criterion.key]: Number(event.target.value),
                }))
              }
            />
          </label>
        ))}
      </div>
      <p className="mt-2 font-[family-name:var(--font-mono)] text-sm text-[var(--text)]">
        Corrected total: {total}/20{' '}
        <span className="text-[var(--text-3)]">
          (automated: {props.engineScore.total_score}/20)
        </span>
      </p>
      <label className="form-label mt-3" htmlFor="override-reason">
        Reason (required)
        <textarea
          id="override-reason"
          className="form-control"
          rows={2}
          placeholder="Why the automated score is wrong for this draft"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      {error && (
        <p className="mt-2 text-xs text-[var(--conflict)]" role="alert">
          {error}
        </p>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          className="btn btn-primary btn-sm mb-0"
          type="button"
          disabled={isSaving || !reason.trim()}
          onClick={async () => {
            setIsSaving(true)
            setError(null)
            try {
              await submitRubricOverride(props.reviewQueueItemId, { ...scores, reason })
              setIsOpen(false)
              setReason('')
              props.onSaved()
            } catch (caught) {
              setError(caught instanceof Error ? caught.message : 'Could not save the correction')
            } finally {
              setIsSaving(false)
            }
          }}
        >
          {isSaving ? 'Saving...' : 'Record correction'}
        </button>
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={() => setIsOpen(false)}
        >
          Cancel
        </button>
      </div>
    </div>
  )
}

/**
 * Shows flagged evidence beside verification and rubric signals, plus the
 * expert decision form when the signed-in role is allowed to decide.
 * Reused by the supervisor page (decisions enabled) and the examiner page
 * (read-only inspection).
 */
export function ReviewDetailPanel(props: {
  canDecide: boolean
  reviewDetail: ReviewQueueDetail | null
  decisionForm: DecisionFormState
  /* Takes an updater, not just a value: verdict clicks can land in the same
     React batch, and a value built from a stale props snapshot silently drops
     the earlier one. A lost verdict would leave the supervisor believing they
     recorded a judgement that was never sent. */
  setDecisionForm: Dispatch<SetStateAction<DecisionFormState>>
  isSubmittingDecision: boolean
  onSubmitDecision: (decision: ExpertDecisionPayload['decision_type']) => void
  /** Re-reads the case after a correction is recorded. */
  onReloadDetail?: () => void
}) {
  /* Bibliography order stays available: a reviewer reading alongside the draft
     needs to find an entry where the student put it. */
  const [orderBy, setOrderBy] = useState<'triage' | 'bibliography'>('triage')
  const [isPacketOpen, setIsPacketOpen] = useState(false)
  const detail = props.reviewDetail
  if (!detail) {
    return (
      <EmptyState
        title="No case open"
        copy="Pick a routed case from the queue to read its citations, reference verification, rubric scoring, and decision history side by side."
      />
    )
  }

  /* Authority is per case, not per role. A supervisor holds both relationships
     across their queue: they decide their own students' cases and advise on
     cases where they are co-supervisor. The server refuses a decision from an
     adviser either way; this keeps the screen from offering a control that
     would always fail. */
  const isAdvisory = detail.item.viewer_role === 'co'
  const canDecide = props.canDecide && !isAdvisory

  return (
    <div className="card">
      <div className="card-header card-heading">
        <div>
          <h2 className="h5">{detail.item.title}</h2>
          <p className="text-sm text-secondary mb-0">
            {detail.item.student_name} · {detail.item.status}
          </p>
        </div>
        {/* The whole record in one readable document. Academic judgements get
            appealed, and an appeal needs the evidence in a form a person can
            read rather than a database a developer has to query. */}
        <button
          className="btn btn-outline-dark btn-sm mb-0"
          type="button"
          onClick={() => setIsPacketOpen(true)}
        >
          Evidence record
        </button>
      </div>
      {isPacketOpen && (
        <EvidencePacketModal
          submissionId={detail.item.submission_id}
          onClose={() => setIsPacketOpen(false)}
        />
      )}
      <div className="card-body">
        <CheckCoverageBanner coverage={detail.check_coverage} />
        <div className="row g-3 mb-4">
          <div className="col-md-3">
            <StatTile label="Score" value={`${detail.rubric_score.total_score}/20`} />
          </div>
          <div className="col-md-3">
            <StatTile label="Risk" value={detail.risk_assessment.risk_level} />
          </div>
          <div className="col-md-3">
            <StatTile
              label="Confidence"
              value={`${Math.round(detail.risk_assessment.confidence * 100)}%`}
            />
          </div>
          <div className="col-md-3">
            <StatTile label="Priority" value={detail.item.priority} />
          </div>
        </div>
        <p className="text-sm">{detail.risk_assessment.explanation}</p>
        {/* The threshold in force when this was routed. Without it a row saying
            "auto approved" cannot be audited once the setting moves. */}
        {detail.risk_assessment.high_confidence_threshold !== null && (
          <p className="font-[family-name:var(--font-mono)] text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-3)]">
            Auto-approval threshold in force: {detail.risk_assessment.high_confidence_threshold}
          </p>
        )}
        {detail.rubric_score.overrides.length > 0 && (
          <div className="mt-3 rounded-[var(--r-md)] border border-[var(--caution-line)] bg-[var(--caution-bg)] p-3">
            <p className="mb-1 text-sm font-semibold text-[var(--caution)]">
              Supervisor corrected this score to {detail.rubric_score.overrides[0].total_score}/20
            </p>
            <p className="mb-0 text-xs text-[var(--text-2)]">
              {detail.rubric_score.overrides[0].reason}
            </p>
            {detail.rubric_score.overrides.length > 1 && (
              <p className="mt-1 mb-0 text-xs text-[var(--text-3)]">
                {detail.rubric_score.overrides.length - 1} earlier correction
                {detail.rubric_score.overrides.length - 1 === 1 ? '' : 's'} on record.
              </p>
            )}
          </div>
        )}
        {canDecide && detail.item.status !== 'decided' && (
          <RubricOverrideForm
            reviewQueueItemId={detail.item.id}
            engineScore={detail.rubric_score}
            onSaved={() => props.onReloadDetail?.()}
          />
        )}
        <hr />
        <div className="card-heading">
          <h3 className="h6 mb-0">References</h3>
          {/* Ordering, not filtering: every reference stays on the page, so a
              supervisor can record a verdict on any of them. The old view cut
              the list at six, which silently capped how much of a bibliography
              could be judged at all. */}
          <div className="detail-tabs" role="group" aria-label="Reference order">
            <button
              type="button"
              className={`detail-tab ${orderBy === 'triage' ? 'detail-tab-active' : ''}`}
              aria-pressed={orderBy === 'triage'}
              onClick={() => setOrderBy('triage')}
            >
              Needs attention first
            </button>
            <button
              type="button"
              className={`detail-tab ${orderBy === 'bibliography' ? 'detail-tab-active' : ''}`}
              aria-pressed={orderBy === 'bibliography'}
              onClick={() => setOrderBy('bibliography')}
            >
              Bibliography order
            </button>
          </div>
        </div>
        <div className="evidence-list">
          {[...detail.parsed_document.references]
            .sort((a, b) =>
              orderBy === 'bibliography'
                ? a.bibliography_index - b.bibliography_index
                : triageRank(a) - triageRank(b) || a.bibliography_index - b.bibliography_index,
            )
            .map((reference) => (
            <div className="border-bottom py-3" key={reference.id}>
              <p className="text-sm font-weight-bold mb-1">
                {/* Keep the position visible: once the list is re-ordered, the
                    reviewer still needs to find this entry in the student's
                    actual document. */}
                <span className="font-[family-name:var(--font-mono)] text-[0.68rem] text-[var(--text-3)]">
                  [{reference.bibliography_index}]
                </span>{' '}
                {reference.title ?? 'Untitled reference'}
              </p>
              <p className="text-xs text-secondary mb-1">{reference.raw_text}</p>
              {reference.latest_verification && (
                <VerificationEvidenceSummary verification={reference.latest_verification} />
              )}
              {/* The AI's separate opinion, shown beside the Crossref record rather
                  than replacing it. A fabrication flag is a prompt to check the
                  source; the decision below is still the supervisor's. */}
              {reference.plausibility_assessment && (
                <p
                  className={`mt-2 mb-0 rounded-[var(--r-sm)] border px-2.5 py-1.5 text-xs ${
                    reference.plausibility_assessment.status === 'likely_fabricated'
                      ? 'border-[var(--conflict-line)] bg-[var(--conflict-bg)] text-[var(--conflict)]'
                      : reference.plausibility_assessment.status === 'likely_genuine'
                        ? 'border-[var(--verify-line)] bg-[var(--verify-bg)] text-[var(--verify)]'
                        : 'border-[var(--caution-line)] bg-[var(--caution-bg)] text-[var(--caution)]'
                  }`}
                >
                  <strong>AI fabrication check:</strong>{' '}
                  {reference.plausibility_assessment.status.replaceAll('_', ' ')} · confidence{' '}
                  {Math.round(reference.plausibility_assessment.confidence * 100)}% —{' '}
                  {reference.plausibility_assessment.match_explanation}
                </p>
              )}
              {canDecide && detail.item.status !== 'decided' && (
                <ReferenceVerdictControl
                  referenceId={reference.id}
                  selected={props.decisionForm.referenceVerdicts[reference.id]}
                  onSelect={(verdict) => {
                    props.setDecisionForm((current) => {
                      const next = { ...current.referenceVerdicts }
                      if (verdict === undefined) {
                        delete next[reference.id]
                      } else {
                        next[reference.id] = verdict
                      }
                      return { ...current, referenceVerdicts: next }
                    })
                  }}
                />
              )}
            </div>
          ))}
        </div>
        <CrawlRecommendationSection
          submissionId={detail.item.submission_id}
          recommendations={detail.crawl_recommendations}
          references={detail.parsed_document.references}
        />
        {detail.claim_analysis && (
          <section className="mt-4" aria-labelledby="review-claims-heading">
            <h3 className="h6" id="review-claims-heading">Claim-evidence analysis</h3>
            <p className="text-sm text-secondary">
              {detail.claim_analysis.claim_count} claims · {detail.claim_analysis.review_required_count} require expert review
            </p>
            <div className="d-grid gap-2">
              {detail.claim_analysis.claims.map((claim) => (
                <div className="metric-box" key={claim.id}>
                  <div className="d-flex flex-wrap gap-2 mb-2">
                    <span className="badge bg-gradient-secondary">{claim.claim_type}</span>
                    <span className={`badge ${claim.evidence[0]?.support_status === 'supported' ? 'bg-success' : 'bg-warning'}`}>
                      {claim.evidence[0]?.support_status.replaceAll('_', ' ') ?? 'unverified'}
                    </span>
                    {claim.logical_consistency_status === 'possible_conflict' && <span className="badge bg-danger">possible conflict</span>}
                  </div>
                  <p className="text-sm font-weight-bold mb-1">{claim.claim_text}</p>
                  <p className="text-xs text-secondary mb-0">{claim.evidence[0]?.explanation}</p>
                  {claim.evidence[0]?.evidence_json.ai_assessment && (
                    <p className="text-xs mt-2 mb-1"><strong>Grounded AI:</strong> {claim.evidence[0].evidence_json.ai_assessment.failure_mode.replaceAll('_', ' ')} · confidence {Math.round(claim.evidence[0].evidence_json.ai_assessment.confidence * 100)}%</p>
                  )}
                  {claim.evidence[0]?.evidence_json.ingested_paper_excerpts?.map((item) => (
                    <details className="mt-2" key={item.evidence_id}>
                      <summary className="text-xs font-weight-bold">Ingested evidence: {item.paper_title}</summary>
                      <p className="text-xs text-secondary mt-1 mb-0">{item.excerpt}</p>
                      <span className="text-xs text-secondary">Evidence ID: {item.evidence_id}</span>
                    </details>
                  ))}
                </div>
              ))}
            </div>
          </section>
        )}
        {/* Above the decision controls, deliberately. This is evidence, and a
            reviewer who meets Approve/Reject first has already been nudged
            toward an answer before reading the second opinion that was paid
            for. */}
        <CouncilSection deliberations={detail.council_deliberations} />

        {canDecide && detail.item.status !== 'decided' && (
          <>
            <hr />
            <h3 className="h6">Expert Decision</h3>
            {(() => {
              const judged = Object.keys(props.decisionForm.referenceVerdicts).length
              const shown = detail.parsed_document.references.length
              return (
                <p className="text-xs text-secondary">
                  {judged === 0
                    ? 'No reference has been individually judged. That is recorded as "not checked by a human", not as agreement.'
                    : `${judged} of ${shown} references judged. The rest are recorded as not individually checked.`}
                </p>
              )
            })()}
            <textarea
              className="form-control mb-3"
              rows={3}
              aria-label="Decision comments"
              placeholder="Comments are required for reject or revision decisions"
              value={props.decisionForm.comments}
              onChange={(event) =>
                props.setDecisionForm((current) => ({
                  ...current,
                  comments: event.target.value,
                }))
              }
            />
            <div className="d-flex flex-wrap gap-2">
              <button
                className="btn bg-gradient-success mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('approve')}
              >
                Approve
              </button>
              <button
                className="btn bg-gradient-warning mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('revision_required')}
              >
                Revision
              </button>
              <button
                className="btn bg-gradient-danger mb-0"
                type="button"
                disabled={props.isSubmittingDecision}
                onClick={() => props.onSubmitDecision('reject')}
              >
                Reject
              </button>
            </div>
          </>
        )}
        {detail.item.status === 'decided' && (
          <div className="alert alert-info mt-4 mb-0" role="status">
            This case has a final expert decision and is now read-only.
          </div>
        )}
        <ReviewCommentsSection
          reviewQueueItemId={detail.item.id}
          comments={detail.comments}
          canComment={props.canDecide}
          isAdvisory={isAdvisory}
          onPosted={() => props.onReloadDetail?.()}
        />
        {detail.decisions.length > 0 && (
          <section className="mt-4" aria-labelledby="decision-history-heading">
            <h3 className="h6" id="decision-history-heading">Decision history</h3>
            {detail.decisions.map((decision) => (
              <div className="border-top py-3" key={decision.id}>
                <p className="text-sm font-weight-bold mb-1">
                  {decision.decision_type.replace('_', ' ')}
                  {decision.overrides_routing ? ' · routing overridden' : ''}
                </p>
                <p className="text-sm mb-0">{decision.comments}</p>
                {decision.reference_verdicts.length > 0 && (
                  <ul className="mt-2 mb-0 flex flex-wrap gap-1.5">
                    {decision.reference_verdicts.map((verdict) => (
                      <li
                        key={verdict.id}
                        className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] px-2 py-1 font-[var(--font-mono)] text-[0.68rem] text-[var(--text-2)]"
                      >
                        {verdict.verdict} · {verdict.assessed_source ?? 'no check'}{' '}
                        {verdict.assessed_status ?? ''}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </section>
        )}
      </div>
    </div>
  )
}


/**
 * Advisory notes on a routed case.
 *
 * Under the main-decides model this is the co-supervisor's only way into the
 * record, so it sits on the same screen as the evidence rather than behind a
 * tab: advice the deciding supervisor has to go looking for is advice that
 * arrives after the decision.
 *
 * A note is not a decision and is never presented as one - no verdict, no
 * status change, and the author's relationship to the student is shown on every
 * row so the reader can weigh it.
 */
function ReviewCommentsSection(props: {
  reviewQueueItemId: string
  comments: ReviewComment[]
  canComment: boolean
  isAdvisory: boolean
  onPosted: () => void
}) {
  const [body, setBody] = useState('')
  const [isPosting, setIsPosting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  return (
    <section className="mt-4" aria-labelledby="review-comments-heading">
      <h3 className="h6" id="review-comments-heading">
        Supervisor comments
      </h3>
      <p className="text-[0.8125rem] text-[var(--text-2)]">
        {props.isAdvisory
          ? 'You are co-supervisor on this case. The main supervisor records the decision; your comments go to them.'
          : 'Notes from you and any co-supervisors. Comments do not change the outcome on their own.'}
      </p>

      {props.comments.length === 0 ? (
        <p className="mt-2 text-[0.8125rem] text-[var(--text-2)]">No comments yet.</p>
      ) : (
        <ul className="mt-2 flex flex-col gap-2">
          {props.comments.map((comment) => (
            <li
              key={comment.id}
              className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)] p-3"
            >
              <p className="mb-1 text-[0.8125rem] font-semibold text-[var(--text)]">
                {comment.author_name}
                <span className="ml-2 font-normal text-[var(--text-2)]">
                  {comment.author_role === 'main' ? 'Main supervisor' : 'Co-supervisor'}
                </span>
              </p>
              <p className="mb-0 whitespace-pre-line text-[0.8125rem] text-[var(--text-2)]">
                {comment.body}
              </p>
            </li>
          ))}
        </ul>
      )}

      {props.canComment && (
        <div className="mt-3">
          <label className="form-label text-sm" htmlFor="review-comment-body">
            Add a comment
          </label>
          <textarea
            id="review-comment-body"
            className="form-control"
            rows={3}
            value={body}
            onChange={(event) => setBody(event.target.value)}
            placeholder="What should the deciding supervisor know?"
          />
          {error && (
            <p className="mt-1 mb-0 text-[0.8125rem] text-[var(--danger,#b42318)]" role="alert">
              {error}
            </p>
          )}
          <button
            type="button"
            className="btn btn-outline-dark btn-sm mt-2 mb-0"
            disabled={isPosting || body.trim().length === 0}
            onClick={async () => {
              setIsPosting(true)
              setError(null)
              try {
                await submitReviewComment(props.reviewQueueItemId, body.trim())
                setBody('')
                props.onPosted()
              } catch (caught) {
                setError(caught instanceof Error ? caught.message : 'Could not post the comment.')
              } finally {
                setIsPosting(false)
              }
            }}
          >
            {isPosting ? 'Posting...' : 'Post comment'}
          </button>
        </div>
      )}
    </section>
  )
}


/**
 * THE_COUNCIL's readings of references one model could not settle.
 *
 * Collapsed by default and placed with the evidence rather than the decision
 * controls, because that is what it is: a second opinion a supervisor may read,
 * not an instruction. Nothing here feeds the rubric, the risk band, or routing.
 *
 * Each member is shown separately beneath the synthesis. Presenting only the
 * Chairman would hide the disagreement that justified escalating in the first
 * place - and that disagreement is the reason to trust or distrust the
 * synthesis above it.
 */
function CouncilMarkdown({ content }: { content: string }) {
  return (
    <Markdown
      remarkPlugins={[remarkGfm]}
      components={{
        h1: ({ children }) => <h4 className="mt-3 mb-2 text-[0.9375rem] font-semibold text-[var(--text)]">{children}</h4>,
        h2: ({ children }) => <h5 className="mt-3 mb-2 text-[0.875rem] font-semibold text-[var(--text)]">{children}</h5>,
        h3: ({ children }) => <h6 className="mt-3 mb-2 text-[0.8125rem] font-semibold text-[var(--text)]">{children}</h6>,
        p: ({ children }) => <p className="mb-3 text-[0.8125rem] leading-relaxed text-[var(--text)]">{children}</p>,
        ul: ({ children }) => <ul className="mb-3 list-disc space-y-1 pl-5 text-[0.8125rem] leading-relaxed text-[var(--text)]">{children}</ul>,
        ol: ({ children }) => <ol className="mb-3 list-decimal space-y-1 pl-5 text-[0.8125rem] leading-relaxed text-[var(--text)]">{children}</ol>,
        // A link inside the draft must not navigate the reviewer away from the review.
        a: ({ href, children }) => (
          <a className="text-[var(--signal)] underline" href={href} target="_blank" rel="noopener noreferrer">{children}</a>
        ),
      }}
    >
      {content}
    </Markdown>
  )
}

function CouncilSection({ deliberations }: { deliberations: CouncilDeliberation[] }) {
  return (
    <section className="mt-4" aria-labelledby="council-heading">
      <h3 className="h6" id="council-heading">
        Council review
      </h3>
      {deliberations.length === 0 ? (
        <p className="text-[0.8125rem] text-[var(--text-2)]">
          No Council review was recorded for this submission. The Council is consulted only
          when an automated source check is unresolved, low-confidence, or likely fabricated.
        </p>
      ) : (
        <>
      <p className="text-[0.8125rem] text-[var(--text-2)]">
        {deliberations.length} source{deliberations.length === 1 ? '' : 's'} the automated
        check could not settle {deliberations.length === 1 ? 'was' : 'were'} put to a panel
        of reviewers. This is a second opinion for you to weigh — it does not change the
        score, the risk level, or the decision.
      </p>

      <ul className="mt-2 flex flex-col gap-2">
        {deliberations.map((deliberation) => (
          <li
            key={deliberation.id}
            className="rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface-sunken)]"
          >
            <details>
              <summary className="cursor-pointer px-3 py-2.5 text-[0.8125rem] text-[var(--text)]">
                <span className="font-semibold">{deliberation.subject || 'Source'}</span>
                <span className="ml-2 text-[var(--text-2)]">
                  {deliberation.escalation_reason}
                </span>
                {/* A panel that could not finish must not read like one that did. */}
                {deliberation.status !== 'complete' && (
                  <span className="ml-2 rounded-[var(--r-sm)] border border-[var(--line)] px-1.5 py-0.5 text-[0.6875rem] uppercase tracking-wide text-[var(--text-2)]">
                    {deliberation.status === 'partial' ? 'no synthesis' : 'unavailable'}
                  </span>
                )}
              </summary>

              <div className="border-t border-[var(--line)] px-3 py-3">
                {deliberation.chairman_verdict ? (
                  <div className="mb-3">
                    <p className="mb-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
                      Synthesis
                    </p>
                    <CouncilMarkdown content={deliberation.chairman_verdict} />
                  </div>
                ) : (
                  <p className="mb-3 text-[0.8125rem] text-[var(--text-2)]">
                    The panel did not reach a synthesis. The individual readings below are
                    unreconciled — the disagreement is yours to resolve.
                  </p>
                )}

                {deliberation.member_responses.map((member) => (
                  <div key={member.soul} className="border-t border-[var(--line)] pt-3">
                    <p className="mb-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
                      {member.soul.replace(/_/g, ' ')}
                    </p>
                    <CouncilMarkdown content={member.response} />
                  </div>
                ))}

                <p className="mt-2 mb-0 font-[family-name:var(--font-mono)] text-[0.625rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
                  {deliberation.provider} · {deliberation.model || 'default model'}
                </p>
              </div>
            </details>
          </li>
        ))}
      </ul>
        </>
      )}
    </section>
  )
}


/** What the student's own DOI resolves to. A DOI registered nowhere, or one
 * that resolves to a different paper, is stated plainly; it is evidence for
 * the supervisor, not a verdict. */
function DoiResolutionNote({ resolution }: { resolution: DoiResolution }) {
  const doiLink = (
    <a href={`https://doi.org/${resolution.doi}`} target="_blank" rel="noopener noreferrer">{resolution.doi}</a>
  )
  if (resolution.status === 'not_registered') {
    return (
      <p className="mb-1 text-xs text-[var(--caution)]">
        Cited DOI {doiLink} is not registered with any DOI agency. Strong sign the DOI is wrong or invented.
      </p>
    )
  }
  if (resolution.status === 'lookup_failed') {
    return <p className="mb-1 text-xs text-[var(--text-3)]">Cited DOI {doiLink} could not be checked (lookup failed).</p>
  }
  if (resolution.agrees) {
    return (
      <p className="mb-1 text-xs text-[var(--text-2)]">
        Cited DOI {doiLink} resolves to this work ({resolution.registered_year ?? 'year unknown'}).
      </p>
    )
  }
  const reasons = [
    (resolution.title_similarity ?? 0) < 0.72 ? 'a different title' : null,
    resolution.year_match === false ? `year ${resolution.registered_year}` : null,
    resolution.author_match === false ? 'a different first author' : null,
  ].filter(Boolean)
  return (
    <p className="mb-1 text-xs text-[var(--caution)]">
      Cited DOI {doiLink} belongs to a different record: "{resolution.registered_title}" ({reasons.join(', ')}).
    </p>
  )
}

function venueLabel(check: VenueCheck): string {
  const issue = check.issue ? `(${check.issue})` : ''
  return `${check.journal} ${check.volume}${issue}, pp. ${check.first_page}–${check.last_page}`
}

function VenueArticleLink({ article }: { article: VenueArticle }) {
  const label = `${article.title}${article.page ? ` (pp. ${article.page})` : ''}`
  return article.doi ? (
    <a href={`https://doi.org/${article.doi}`} target="_blank" rel="noopener noreferrer">{label}</a>
  ) : (
    <>{label}</>
  )
}

/** What the cited journal issue's table of contents says.
 *
 * Wording stays at "not found in the indexed issue" rather than "fabricated":
 * Crossref coverage of an issue can be partial, and the decision is the
 * supervisor's.
 */
function VenueCheckNote({ check }: { check: VenueCheck }) {
  const where = venueLabel(check)
  const listed = check.issue_articles ?? []
  let tone = 'text-[var(--text-2)]'
  let message: string
  let articles: VenueArticle[] = []
  switch (check.status) {
    case 'found_in_issue':
      message = `Issue check: an article with this title is listed in ${where}.`
      articles = check.matched ? [check.matched] : []
      break
    case 'pages_occupied':
      tone = 'text-[var(--caution)]'
      message = `Issue check: in the indexed ${where}, the cited pages belong to a different article. Strong sign the reference is wrong or invented.`
      articles = check.occupying_articles ?? []
      break
    case 'not_in_issue':
      tone = 'text-[var(--caution)]'
      message = `Issue check: ${where} is indexed (${check.issue_article_count ?? listed.length} items), and none of them matches this title.`
      articles = listed
      break
    case 'issue_not_indexed':
      message = `Issue check inconclusive: Crossref lists no research articles for ${where}, so the issue cannot be compared.`
      break
    case 'journal_not_found':
      message = `Issue check inconclusive: no Crossref journal named "${check.journal}" was found. The journal title itself may be wrong.`
      break
    default:
      message = 'Issue check could not run (lookup failed). Check the journal table of contents manually.'
  }
  return (
    <div className="mb-1 text-xs">
      <p className={`mb-1 ${tone}`}>{message}</p>
      {articles.length > 0 && (
        <details className="text-[var(--text-2)]">
          <summary className="cursor-pointer">
            {check.status === 'not_in_issue'
              ? `Articles listed in this issue (${articles.length})`
              : check.status === 'pages_occupied'
                ? `Articles on the cited pages (${articles.length})`
                : 'Show the listed article'}
          </summary>
          <ul className="mb-0 mt-1 list-disc pl-4">
            {articles.map((article) => (
              <li key={`${article.doi ?? ''}:${article.title}`}><VenueArticleLink article={article} /></li>
            ))}
          </ul>
        </details>
      )}
    </div>
  )
}

/** Ways to reach the cited paper itself, strongest first.
 *
 * A matched candidate opens directly. Without one, the supervisor gets
 * ready-made searches of the exact title. Only the reference title leaves the app, and only when the
 * supervisor clicks: no thesis text is sent anywhere.
 */
function PaperLookupLinks({
  title,
  citation,
  recommendation,
}: {
  title: string
  citation: string | null | undefined
  recommendation: ReferenceCrawlRecommendation
}) {
  const quoted = encodeURIComponent(`"${title}"`)
  const links: { label: string; href: string; primary?: boolean }[] = []
  if (recommendation.status === 'candidate_found') {
    const paper = recommendation.candidate_full_text_url ?? recommendation.candidate_url
    if (paper) links.push({ label: 'View paper', href: paper, primary: true })
  }
  // A rejected closest result is deliberately not linked here: it sat beside
  // "View paper"-style links and read as the cited work. It stays reachable
  // from the "Closest result rejected" line, labelled as rejected.
  links.push(
    { label: 'Search Google Scholar', href: `https://scholar.google.com/scholar?q=${quoted}` },
    { label: 'Search Crossref', href: `https://search.crossref.org/search/works?q=${encodeURIComponent(citation ?? title)}&from_ui=yes` },
  )
  return (
    <p className="mb-2 flex flex-wrap gap-x-3 gap-y-1 text-xs">
      {links.map((link) => (
        <a
          key={link.label}
          href={link.href}
          target="_blank"
          rel="noopener noreferrer"
          className={link.primary ? 'font-semibold' : undefined}
        >
          {link.label} ↗
        </a>
      ))}
    </p>
  )
}
