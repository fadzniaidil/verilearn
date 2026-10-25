import { useCallback, useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'

import {
  decidePapers,
  fetchPaperSearch,
  fetchPaperSearches,
  stageApprovedPapers,
  startPaperSearch,
} from '../../api/paperCrawl'
import type { CrawlCandidate, CrawlDecision, CrawlJob, CrawlJobDetail, CrawlRelevance } from '../../api/paperCrawl'

const RUNNING: CrawlJob['status'][] = ['queued', 'searching', 'screening', 'staging']

const STATUS_COPY: Record<CrawlJob['status'], string> = {
  queued: 'Queued…',
  searching: 'Planning queries and searching OpenAlex, Semantic Scholar and arXiv…',
  screening: 'AI is ranking the results…',
  ready: 'Ready for your decisions',
  staging: 'Downloading approved papers…',
  failed: 'Search failed',
}

const RELEVANCE_LABEL: Record<CrawlRelevance, string> = {
  high: 'AI · high',
  medium: 'AI · medium',
  low: 'AI · low',
  off_topic: 'AI · off-topic',
}

const RELEVANCE_TONE: Record<CrawlRelevance, string> = {
  high: 'text-[var(--verify)]',
  medium: 'text-[var(--text)]',
  low: 'text-[var(--caution)]',
  off_topic: 'text-[var(--text-3)]',
}

const DECISION_LABEL: Record<CrawlDecision, string> = {
  pending: '',
  approved: 'Approved',
  rejected: 'Rejected',
  staged: 'Staged',
  skipped_no_oa: 'No free copy',
  failed: 'Download failed',
}

const DECISION_TONE: Record<CrawlDecision, string> = {
  pending: '',
  approved: 'text-[var(--verify)]',
  rejected: 'text-[var(--text-3)]',
  staged: 'text-[var(--verify)]',
  skipped_no_oa: 'text-[var(--caution)]',
  failed: 'text-[var(--conflict)]',
}

function screeningNote(job: CrawlJob): string | null {
  if (job.screening_status === 'ai_disabled') return 'AI ranking is switched off; results are unranked.'
  if (job.screening_status === 'ai_failed') return 'The AI could not rank these results; they are unranked.'
  if (job.screening_status === 'ai_partial') return 'Some results could not be ranked by the AI.'
  return null
}

function CandidateRow({
  candidate,
  selected,
  onToggle,
}: {
  candidate: CrawlCandidate
  selected: boolean
  onToggle: () => void
}) {
  const selectable = candidate.decision !== 'staged'
  const meta = [candidate.year, candidate.venue, candidate.source_db].filter(Boolean).join(' · ')
  return (
    <li className="grid grid-cols-[1.5rem_minmax(0,1fr)] gap-x-3 px-2 py-3">
      <input
        type="checkbox"
        className="form-check-input mt-1"
        checked={selected}
        disabled={!selectable}
        onChange={onToggle}
        aria-label={`Select ${candidate.title}`}
      />
      <div className="min-w-0">
        <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
          {candidate.landing_page_url ? (
            <a
              href={candidate.landing_page_url}
              target="_blank"
              rel="noopener noreferrer"
              className="font-semibold text-[var(--text)]"
            >
              {candidate.title}
            </a>
          ) : (
            <span className="font-semibold text-[var(--text)]">{candidate.title}</span>
          )}
          {candidate.ai_relevance && (
            <span className={`text-[0.75rem] font-semibold ${RELEVANCE_TONE[candidate.ai_relevance]}`}>
              {RELEVANCE_LABEL[candidate.ai_relevance]}
              {candidate.ai_confidence !== null && ` · ${Math.round(candidate.ai_confidence * 100)}%`}
            </span>
          )}
          {DECISION_LABEL[candidate.decision] && (
            <span className={`text-[0.75rem] font-semibold ${DECISION_TONE[candidate.decision]}`}>
              {DECISION_LABEL[candidate.decision]}
            </span>
          )}
        </div>
        {meta && <p className="mb-0 text-[0.75rem] text-[var(--text-3)]">{meta}</p>}
        {candidate.ai_reason && <p className="mb-0 mt-1 text-[0.8125rem] text-[var(--text-2)]">{candidate.ai_reason}</p>}
        <p className="mb-0 mt-1 text-[0.75rem]">
          {candidate.oa_pdf_url ? (
            <span className="text-[var(--text-2)]">{candidate.copy_label ?? 'Free full text available'}</span>
          ) : (
            <span className="text-[var(--caution)]">
              No free copy found. Get it through the library, then add it with “Upload a paper”.
            </span>
          )}
        </p>
        {candidate.error && <p role="alert" className="mb-0 mt-1 text-[0.75rem] text-[var(--conflict)]">{candidate.error}</p>}
      </div>
    </li>
  )
}

/** AI-guided paper search: the AI plans queries and ranks results; a person
 * approves what is downloaded, and the vault's own import ingests it. */
export function PaperSearchPanel({ onStaged }: { onStaged: () => void }) {
  const [topic, setTopic] = useState('')
  const [keywords, setKeywords] = useState('')
  const [yearFrom, setYearFrom] = useState('')
  const [yearTo, setYearTo] = useState('')
  const [recent, setRecent] = useState<CrawlJob[]>([])
  const [job, setJob] = useState<CrawlJobDetail | null>(null)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [showAll, setShowAll] = useState(false)
  const [freeOnly, setFreeOnly] = useState(false)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null)

  const refreshRecent = useCallback(() => {
    fetchPaperSearches()
      .then(setRecent)
      .catch(() => setRecent([]))
  }, [])

  useEffect(() => {
    refreshRecent()
  }, [refreshRecent])

  const open = useCallback(async (jobId: string) => {
    try {
      setJob(await fetchPaperSearch(jobId))
      setSelected(new Set())
    } catch (caught) {
      setMessage({ kind: 'error', text: caught instanceof Error ? caught.message : 'Could not load the search.' })
    }
  }, [])

  // Poll while the search or staging runs; stop as soon as it settles.
  const jobId = job?.id
  const jobStatus = job?.status
  useEffect(() => {
    if (!jobId || !jobStatus || !RUNNING.includes(jobStatus)) return
    const timer = window.setTimeout(async () => {
      try {
        const next = await fetchPaperSearch(jobId)
        setJob(next)
        if (!RUNNING.includes(next.status)) {
          refreshRecent()
          if (jobStatus === 'staging') onStaged()
        }
      } catch {
        // A missed poll is retried on the next tick.
      }
    }, 3000)
    return () => window.clearTimeout(timer)
  }, [jobId, jobStatus, onStaged, refreshRecent])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setMessage(null)
    try {
      const started = await startPaperSearch({
        topic,
        keywords: keywords.split(',').map((word) => word.trim()).filter(Boolean),
        year_from: yearFrom ? Number(yearFrom) : null,
        year_to: yearTo ? Number(yearTo) : null,
      })
      setJob({ ...started, candidates: [] })
      setSelected(new Set())
      refreshRecent()
    } catch (caught) {
      setMessage({ kind: 'error', text: caught instanceof Error ? caught.message : 'Could not start the search.' })
    } finally {
      setBusy(false)
    }
  }

  const visible = useMemo(() => {
    return (job?.candidates ?? []).filter(
      (candidate) =>
        (showAll || candidate.ai_relevance === null || ['high', 'medium'].includes(candidate.ai_relevance)) &&
        (!freeOnly || candidate.oa_pdf_url),
    )
  }, [job, showAll, freeOnly])
  const hiddenCount = (job?.candidates.length ?? 0) - visible.length
  const approvedCount = job?.candidates.filter((candidate) => candidate.decision === 'approved').length ?? 0

  function toggle(id: string) {
    setSelected((current) => {
      const next = new Set(current)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  async function decide(kind: 'approve' | 'reject') {
    if (!job || selected.size === 0) return
    setBusy(true)
    setMessage(null)
    try {
      const ids = [...selected]
      const result = await decidePapers(job.id, kind === 'approve' ? { approve: ids, reject: [] } : { approve: [], reject: ids })
      setJob(result.job)
      setSelected(new Set())
      const skipped = result.skipped_no_oa
        ? ` ${result.skipped_no_oa} had no free copy and cannot be downloaded.`
        : ''
      setMessage({
        kind: 'ok',
        text: kind === 'approve' ? `${result.approved} approved.${skipped}` : `${result.rejected} rejected.`,
      })
    } catch (caught) {
      setMessage({ kind: 'error', text: caught instanceof Error ? caught.message : 'Could not record the decisions.' })
    } finally {
      setBusy(false)
    }
  }

  async function stage() {
    if (!job) return
    setBusy(true)
    setMessage(null)
    try {
      const updated = await stageApprovedPapers(job.id)
      setJob({ ...job, ...updated })
      setMessage({ kind: 'ok', text: 'Downloading. When it finishes, run “Import staged” to bring them into the vault.' })
    } catch (caught) {
      setMessage({ kind: 'error', text: caught instanceof Error ? caught.message : 'Could not stage the papers.' })
    } finally {
      setBusy(false)
    }
  }

  const running = job ? RUNNING.includes(job.status) : false
  const plan = job?.query_plan_json
  return (
    <section
      className="mb-5 rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]"
      aria-labelledby="sb-search-heading"
    >
      <h2 id="sb-search-heading" className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
        Find papers
      </h2>
      <p className="mb-4 mt-0.5 text-[0.8125rem] text-[var(--text-3)]">
        The AI turns a topic into searches and ranks what it finds, with a reason. You choose what is downloaded; only free,
        legal copies are fetched, and nothing enters the vault until the import runs.
      </p>

      <form className="grid gap-3 sm:grid-cols-[2fr_1.5fr_0.6fr_0.6fr_auto] sm:items-end" onSubmit={submit}>
        <div>
          <label className="form-label" htmlFor="ps-topic">Topic</label>
          <input
            id="ps-topic"
            className="form-control"
            required
            minLength={3}
            maxLength={500}
            placeholder="e.g. detecting hallucinated citations in AI-generated writing"
            value={topic}
            onChange={(event) => setTopic(event.target.value)}
          />
        </div>
        <div>
          <label className="form-label" htmlFor="ps-keywords">Keywords (optional, comma-separated)</label>
          <input id="ps-keywords" className="form-control" value={keywords} onChange={(event) => setKeywords(event.target.value)} />
        </div>
        <div>
          <label className="form-label" htmlFor="ps-from">From</label>
          <input id="ps-from" className="form-control" type="number" min={1800} max={2100} placeholder="Year" value={yearFrom} onChange={(event) => setYearFrom(event.target.value)} />
        </div>
        <div>
          <label className="form-label" htmlFor="ps-to">To</label>
          <input id="ps-to" className="form-control" type="number" min={1800} max={2100} placeholder="Year" value={yearTo} onChange={(event) => setYearTo(event.target.value)} />
        </div>
        <button className="btn btn-dark mb-0" type="submit" disabled={busy || running}>
          Search
        </button>
      </form>

      {recent.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-2 text-[0.75rem]">
          <span className="text-[var(--text-3)]">Recent:</span>
          {recent.slice(0, 6).map((item) => (
            <button
              key={item.id}
              type="button"
              className={`btn btn-sm mb-0 ${item.id === job?.id ? 'btn-dark' : 'btn-outline-dark'}`}
              onClick={() => void open(item.id)}
              title={`${item.created_by_name ?? ''} · ${new Date(item.created_at).toLocaleString()}`}
            >
              {item.topic.length > 40 ? `${item.topic.slice(0, 40)}…` : item.topic}
            </button>
          ))}
        </div>
      )}

      {message && (
        <p role={message.kind === 'error' ? 'alert' : 'status'} className={`mb-0 mt-3 text-[0.8125rem] ${message.kind === 'error' ? 'text-[var(--conflict)]' : 'text-[var(--verify)]'}`}>
          {message.text}
        </p>
      )}

      {job && (
        <div className="mt-4 border-t border-[var(--line)] pt-4">
          <p className="mb-1 text-[0.875rem] font-semibold text-[var(--text)]">
            {job.topic} <span className="font-normal text-[var(--text-3)]">· {STATUS_COPY[job.status]}</span>
          </p>
          {job.error && <p role="alert" className="mb-1 text-[0.8125rem] text-[var(--conflict)]">{job.error}</p>}
          {plan?.queries && plan.queries.length > 0 && (
            <p className="mb-1 text-[0.75rem] text-[var(--text-3)]">
              {plan.status === 'ai' ? 'AI searches: ' : 'Searched the topic as given: '}
              {plan.queries.map((item) => item.query).join(' · ')}
              {plan.excluded_count ? ` · ${plan.excluded_count} results dropped by exclude terms (${(plan.exclude_terms ?? []).join(', ')})` : ''}
            </p>
          )}
          {screeningNote(job) && <p className="mb-1 text-[0.75rem] text-[var(--caution)]">{screeningNote(job)}</p>}

          {job.candidates.length > 0 && (
            <>
              <div className="my-3 flex flex-wrap items-center gap-3 text-[0.8125rem]">
                <label className="flex items-center gap-1.5">
                  <input type="checkbox" className="form-check-input m-0" checked={showAll} onChange={(event) => setShowAll(event.target.checked)} />
                  Show low and off-topic
                </label>
                <label className="flex items-center gap-1.5">
                  <input type="checkbox" className="form-check-input m-0" checked={freeOnly} onChange={(event) => setFreeOnly(event.target.checked)} />
                  Free copy only
                </label>
                <span className="text-[var(--text-3)]">
                  {visible.length} shown{hiddenCount > 0 ? `, ${hiddenCount} hidden` : ''}
                </span>
                <span className="ml-auto flex flex-wrap gap-2">
                  <button type="button" className="btn btn-outline-dark btn-sm mb-0" disabled={busy || running || selected.size === 0} onClick={() => void decide('approve')}>
                    Approve {selected.size || ''}
                  </button>
                  <button type="button" className="btn btn-outline-dark btn-sm mb-0" disabled={busy || running || selected.size === 0} onClick={() => void decide('reject')}>
                    Reject {selected.size || ''}
                  </button>
                  <button type="button" className="btn btn-dark btn-sm mb-0" disabled={busy || running || approvedCount === 0} onClick={() => void stage()}>
                    Download & stage {approvedCount} approved
                  </button>
                </span>
              </div>
              <ul className="mb-0 divide-y divide-[var(--line)]">
                {visible.map((candidate) => (
                  <CandidateRow
                    key={candidate.id}
                    candidate={candidate}
                    selected={selected.has(candidate.id)}
                    onToggle={() => toggle(candidate.id)}
                  />
                ))}
              </ul>
            </>
          )}
          {job.status === 'ready' && job.candidates.length === 0 && (
            <p className="mb-0 text-[0.8125rem] text-[var(--text-3)]">No papers found. Try a broader topic or a wider year range.</p>
          )}
        </div>
      )}
    </section>
  )
}
