import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'

import { fetchSecondBrainLedger, fetchVaultRuns, rerunAiCheck, startVaultRun, uploadToSecondBrain } from '../api/secondBrainLedger'
import type { LedgerPaper, SecondBrainLedger, VaultCommand, VaultRun } from '../api/secondBrainLedger'
import { EmptyState } from '../components/EmptyState'
import { PaperSearchPanel } from '../components/second-brain/PaperSearchPanel'
import { PageHeader } from '../components/PageHeader'
import { StatTile } from '../components/StatTile'

const SOURCE_LABEL: Record<LedgerPaper['source'], string> = {
  crawl: 'Reference crawl',
  ai_crawl: 'AI paper search',
  manual_upload: 'Upload',
  pre_existing: 'Pre-existing',
}

const STATUS_LABEL: Record<LedgerPaper['status'], string> = {
  staged: 'Staged',
  import_failed: 'Import failed',
  imported: 'In vault',
  rejected: 'Rejected',
  in_vault: 'In vault',
}

/** Who vouched for the paper. A pre-existing paper's review was never recorded,
 * and the ledger says so rather than implying someone checked it. */
function reviewLabel(paper: LedgerPaper): string {
  if (paper.review === 'not_recorded') return 'Not recorded'
  const who = paper.reviewer_name ?? 'unknown user'
  return paper.review === 'human_upload' ? `Human · uploaded by ${who}` : `Human · approved by ${who}`
}

const AI_LABEL: Record<NonNullable<LedgerPaper['ai_check_status']>, string> = {
  pending: 'AI · checking',
  consistent: 'AI · matches',
  uncertain: 'AI · unsure',
  mismatch: 'AI · mismatch',
  unavailable: 'AI · not checked',
}

const AI_TONE: Record<NonNullable<LedgerPaper['ai_check_status']>, string> = {
  pending: 'text-[var(--text-3)]',
  consistent: 'text-[var(--verify)]',
  uncertain: 'text-[var(--caution)]',
  mismatch: 'text-[var(--conflict)]',
  unavailable: 'text-[var(--text-3)]',
}

/** The AI's second opinion on a staged PDF. Advisory: it never imports or
 * rejects anything, and "not checked" is never shown as a pass. */
function AiCheckDetail({ paper, onChanged }: { paper: LedgerPaper; onChanged: () => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const check = paper.ai_check
  if (!paper.staging_id || !paper.ai_check_status) return null
  return (
    <>
      <dt className="text-[var(--text-3)]">AI metadata check</dt>
      <dd className="mb-0">
        <span className={`font-semibold ${AI_TONE[paper.ai_check_status]}`}>{AI_LABEL[paper.ai_check_status]}</span>
        {check?.confidence !== undefined && <span className="text-[var(--text-3)]"> · confidence {Math.round(check.confidence * 100)}%</span>}
        {check?.identified_title && <span className="block text-[var(--text-2)]">Title in the PDF: {check.identified_title}</span>}
        {(check?.reasons ?? (check?.reason ? [check.reason] : [])).map((reason) => (
          <span key={reason} className="block text-[var(--text-2)]">· {reason}</span>
        ))}
        <span className="block text-[0.75rem] text-[var(--text-3)]">Advisory only: a person approved this paper; the AI does not decide.</span>
        {paper.status === 'staged' && (
          <button
            type="button"
            className="btn btn-outline-dark btn-sm mb-0 mt-1"
            disabled={busy}
            onClick={async () => {
              setBusy(true)
              setError(null)
              try {
                await rerunAiCheck(paper.staging_id as string)
                onChanged()
              } catch (caught) {
                setError(caught instanceof Error ? caught.message : 'Could not run the AI check.')
              } finally {
                setBusy(false)
              }
            }}
          >
            {busy ? 'Checking…' : 'Run AI check again'}
          </button>
        )}
        {error && <span role="alert" className="block text-[var(--conflict)]">{error}</span>}
      </dd>
    </>
  )
}

function formatDate(value: string | null): string {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString()
}

function UploadForm({ onUploaded }: { onUploaded: () => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [doi, setDoi] = useState('')
  const [year, setYear] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!file) return
    const form = event.currentTarget
    setBusy(true)
    setMessage(null)
    try {
      await uploadToSecondBrain({ file, title, doi, year })
      setMessage({ kind: 'ok', text: 'Staged. It enters the vault on the next import run.' })
      setFile(null)
      setTitle('')
      setDoi('')
      setYear('')
      form.reset()
      onUploaded()
    } catch (caught) {
      setMessage({ kind: 'error', text: caught instanceof Error ? caught.message : 'Upload failed.' })
    } finally {
      setBusy(false)
    }
  }

  return (
    <section
      className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]"
      aria-labelledby="sb-upload-heading"
    >
      <h2 id="sb-upload-heading" className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
        Upload a paper
      </h2>
      <p className="mb-4 mt-0.5 text-[0.8125rem] text-[var(--text-3)]">
        You are recorded as the human reviewer. The PDF is staged; the vault's own import converts, ingests and validates it.
      </p>
      <form className="grid gap-3 sm:grid-cols-2" onSubmit={submit}>
        <div className="sm:col-span-2">
          <label className="form-label" htmlFor="sb-file">PDF</label>
          <input
            id="sb-file"
            className="form-control"
            type="file"
            accept="application/pdf,.pdf"
            required
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </div>
        <div className="sm:col-span-2">
          <label className="form-label" htmlFor="sb-title">Title</label>
          <input id="sb-title" className="form-control" required value={title} onChange={(event) => setTitle(event.target.value)} />
        </div>
        <div>
          <label className="form-label" htmlFor="sb-doi">DOI (optional)</label>
          <input id="sb-doi" className="form-control" placeholder="10.xxxx/…" value={doi} onChange={(event) => setDoi(event.target.value)} />
        </div>
        <div>
          <label className="form-label" htmlFor="sb-year">Year (optional)</label>
          <input id="sb-year" className="form-control" inputMode="numeric" pattern="[0-9]{4}" value={year} onChange={(event) => setYear(event.target.value)} />
        </div>
        <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
          <button className="btn btn-dark btn-sm mb-0" type="submit" disabled={busy || !file}>
            {busy ? 'Uploading…' : 'Stage for the Second Brain'}
          </button>
          {message && (
            <p
              role={message.kind === 'error' ? 'alert' : 'status'}
              className={`mb-0 text-[0.8125rem] ${message.kind === 'error' ? 'text-[var(--conflict)]' : 'text-[var(--text-2)]'}`}
            >
              {message.text}
            </p>
          )}
        </div>
      </form>
    </section>
  )
}

const COMMANDS: { command: VaultCommand; label: string; help: string; adminOnly: boolean }[] = [
  { command: 'import-staged', label: 'Import staged', help: 'Convert, ingest and validate every staged paper.', adminOnly: false },
  { command: 'audit', label: 'Audit', help: 'Check for orphans and broken links. Read-only.', adminOnly: true },
  { command: 'validate', label: 'Validate', help: 'Run the vault validator. Read-only.', adminOnly: true },
  { command: 'sync', label: 'Sync indexes', help: 'Rebuild the Literature Matrix and Tag Index.', adminOnly: true },
]

const RUN_STATUS_TONE: Record<VaultRun['status'], string> = {
  queued: 'text-[var(--text-2)]',
  running: 'text-[var(--signal)]',
  succeeded: 'text-[var(--verify)]',
  failed: 'text-[var(--conflict)]',
}

/** Starts the vault's own commands and shows every run with who asked and how it ended.
 *
 * Only one run may be active; while one is, every button is disabled and the
 * list refreshes itself until it finishes. */
function VaultRunsPanel({ isAdmin, onImportFinished }: { isAdmin: boolean; onImportFinished: () => void }) {
  const [runs, setRuns] = useState<VaultRun[]>([])
  const [error, setError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)
  const watchedImport = useRef<string | null>(null)
  const active = runs.find((run) => run.status === 'queued' || run.status === 'running')

  useEffect(() => {
    let cancelled = false
    let timer: number | undefined
    const poll = () => {
      void fetchVaultRuns()
        .then((items) => {
          if (cancelled) return
          // An import that was active on the last poll and has now finished
          // changed the ledger, so the ledger reloads once.
          const watched = watchedImport.current
          const finished = watched && items.find((run) => run.id === watched && run.status !== 'queued' && run.status !== 'running')
          const nowActive = items.find((run) => run.status === 'queued' || run.status === 'running')
          watchedImport.current = nowActive?.command === 'import-staged' ? nowActive.id : null
          if (finished) onImportFinished()
          setRuns(items)
          if (items.some((run) => run.status === 'queued' || run.status === 'running')) {
            timer = window.setTimeout(poll, 3000)
          }
        })
        .catch((caught: unknown) => {
          if (!cancelled) setError(caught instanceof Error ? caught.message : 'Could not load vault runs.')
        })
    }
    poll()
    return () => {
      cancelled = true
      window.clearTimeout(timer)
    }
    // Re-subscribe when a run starts so polling resumes.
  }, [active?.id, onImportFinished])

  async function start(command: VaultCommand) {
    setStarting(true)
    setError(null)
    try {
      const run = await startVaultRun(command)
      setRuns((previous) => [run, ...previous])
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not start the run.')
    } finally {
      setStarting(false)
    }
  }

  return (
    <section
      className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]"
      aria-labelledby="sb-runs-heading"
    >
      <h2 id="sb-runs-heading" className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
        Vault actions
      </h2>
      <p className="mb-4 mt-0.5 text-[0.8125rem] text-[var(--text-3)]">
        These run the vault's own vault_manager.py. One run at a time; each is recorded with who started it.
      </p>
      <div className="mb-4 grid gap-2 sm:grid-cols-2">
        {COMMANDS.filter((item) => isAdmin || !item.adminOnly).map((item) => (
          <div key={item.command} className="flex items-center gap-3 rounded-[var(--r-sm)] border border-[var(--line)] p-3">
            <button
              type="button"
              className="btn btn-outline-dark btn-sm mb-0 shrink-0"
              disabled={starting || Boolean(active)}
              onClick={() => void start(item.command)}
            >
              {item.label}
            </button>
            <span className="text-[0.8125rem] text-[var(--text-3)]">{item.help}</span>
          </div>
        ))}
      </div>
      {!isAdmin && <p className="mb-3 text-[0.75rem] text-[var(--text-3)]">Audit, validate and sync act on the whole vault and are limited to admins.</p>}
      {error && <p role="alert" className="mb-3 text-[0.8125rem] text-[var(--conflict)]">{error}</p>}
      {runs.length === 0 ? (
        <p className="mb-0 text-[0.8125rem] text-[var(--text-3)]">No vault runs yet.</p>
      ) : (
        <ul className="mb-0 divide-y divide-[var(--line)] border-t border-[var(--line)]">
          {runs.map((run) => (
            <li key={run.id}>
              <details>
                <summary className="flex cursor-pointer flex-wrap items-baseline gap-x-3 gap-y-1 px-2 py-2 text-[0.8125rem] hover:bg-[var(--surface-sunken)]">
                  <span className="font-[family-name:var(--font-mono)] text-[var(--text)]">{run.command}</span>
                  <span className={`font-semibold ${RUN_STATUS_TONE[run.status]}`}>
                    {run.status}
                    {run.exit_code !== null && run.exit_code !== 0 ? ` (exit ${run.exit_code})` : ''}
                  </span>
                  <span className="text-[var(--text-3)]">{run.requested_by_name ?? 'unknown'} · {formatDate(run.created_at)}</span>
                  {run.finished_at && <span className="text-[var(--text-3)]">finished {formatDate(run.finished_at)}</span>}
                </summary>
                <pre className="mx-2 mb-2 max-h-80 overflow-auto whitespace-pre-wrap rounded-[var(--r-sm)] bg-[var(--surface-sunken)] p-3 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-2)]">
                  {run.output_tail || (run.status === 'queued' || run.status === 'running' ? 'Running…' : 'No output.')}
                </pre>
              </details>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function LedgerRow({ paper, onChanged }: { paper: LedgerPaper; onChanged: () => void }) {
  const attention =
    paper.status === 'import_failed' ||
    paper.status === 'rejected' ||
    (paper.status === 'staged' && paper.ai_check_status === 'mismatch')
  return (
    <li>
      <details>
        <summary className="grid cursor-pointer grid-cols-[1fr_auto] gap-x-4 gap-y-1 px-2 py-3 hover:bg-[var(--surface-sunken)] lg:grid-cols-[3rem_minmax(0,1fr)_6rem_10rem_6rem]">
          <span className="hidden font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)] lg:block">{paper.year ?? '—'}</span>
          <span className="min-w-0">
            <span className="block font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">{paper.title}</span>
            {paper.doi && <span className="block truncate font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)]">{paper.doi}</span>}
          </span>
          <span className="text-[0.8125rem] text-[var(--text-2)]">{SOURCE_LABEL[paper.source]}</span>
          <span className={`text-[0.8125rem] ${paper.review === 'not_recorded' ? 'text-[var(--text-3)]' : 'text-[var(--text-2)]'}`}>
            {reviewLabel(paper)}
            {paper.ai_check_status && (
              <span className={`block text-[0.75rem] ${AI_TONE[paper.ai_check_status]}`}>{AI_LABEL[paper.ai_check_status]}</span>
            )}
          </span>
          <span className={`text-[0.8125rem] font-semibold ${attention ? 'text-[var(--caution)]' : 'text-[var(--text)]'}`}>{STATUS_LABEL[paper.status]}</span>
        </summary>
        <dl className="mx-2 mb-3 grid grid-cols-[9rem_1fr] gap-x-3 gap-y-1 rounded-[var(--r-sm)] bg-[var(--surface-sunken)] p-3 text-[0.8125rem]">
          <dt className="text-[var(--text-3)]">Added</dt>
          <dd className="mb-0">{paper.source === 'pre_existing' ? 'Before VERILEARN recorded it' : formatDate(paper.added_at)}</dd>
          <dt className="text-[var(--text-3)]">Imported</dt>
          <dd className="mb-0">{paper.source === 'pre_existing' ? '—' : formatDate(paper.imported_at)}</dd>
          {paper.status_reason && (
            <>
              <dt className="text-[var(--text-3)]">Import result</dt>
              <dd className={`mb-0 ${attention ? 'text-[var(--caution)]' : ''}`}>{paper.status_reason}</dd>
            </>
          )}
          {paper.submission_title && (
            <>
              <dt className="text-[var(--text-3)]">Cited in</dt>
              <dd className="mb-0">{paper.submission_title}</dd>
            </>
          )}
          {paper.source_url && (
            <>
              <dt className="text-[var(--text-3)]">Source</dt>
              <dd className="mb-0 break-all">
                <a href={paper.source_url} target="_blank" rel="noopener noreferrer">{paper.source_url}</a>
              </dd>
            </>
          )}
          {paper.original_filename && (
            <>
              <dt className="text-[var(--text-3)]">Uploaded file</dt>
              <dd className="mb-0">{paper.original_filename}</dd>
            </>
          )}
          <dt className="text-[var(--text-3)]">Licence</dt>
          <dd className="mb-0">{paper.license ?? (paper.source === 'pre_existing' ? '—' : 'Not stated')}</dd>
          <AiCheckDetail paper={paper} onChanged={onChanged} />
          <dt className="text-[var(--text-3)]">Vault note</dt>
          <dd className="mb-0 font-[family-name:var(--font-mono)] text-[0.75rem]">
            {paper.vault_note ?? 'Not in the vault yet'}
            {paper.vault_review_status ? ` · ${paper.vault_review_status}` : ''}
          </dd>
        </dl>
      </details>
    </li>
  )
}

export function SecondBrainPage({ isAdmin }: { isAdmin: boolean }) {
  const [ledger, setLedger] = useState<SecondBrainLedger | null>(null)
  const [error, setError] = useState<string | null>(null)
  // Starts true: the first load begins on mount, so the effect never has to
  // set state synchronously.
  const [loading, setLoading] = useState(true)
  const [query, setQuery] = useState('')
  const [source, setSource] = useState('all')
  const [status, setStatus] = useState('all')

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setLedger(await fetchSecondBrainLedger())
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'Could not load the ledger.')
    } finally {
      setLoading(false)
    }
  }, [])

  const reloadLedger = useCallback(() => void load(), [load])

  useEffect(() => {
    void fetchSecondBrainLedger()
      .then(setLedger)
      .catch((caught: unknown) => setError(caught instanceof Error ? caught.message : 'Could not load the ledger.'))
      .finally(() => setLoading(false))
  }, [])

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return (ledger?.items ?? []).filter((paper) => {
      const group = paper.status === 'imported' ? 'in_vault' : paper.status
      return (
        (source === 'all' || paper.source === source) &&
        (status === 'all' || group === status) &&
        (!needle || `${paper.title} ${paper.doi ?? ''} ${paper.reviewer_name ?? ''}`.toLowerCase().includes(needle))
      )
    })
  }, [ledger, query, source, status])

  const summary = ledger?.summary
  return (
    <>
      <PageHeader
        eyebrow="Project second brain"
        title="Second Brain management"
        copy="Every paper in the vault, where it came from, and who vouched for it. Papers enter only through staging and the vault's own import."
      />

      <div className="mb-5 grid gap-3 sm:grid-cols-4">
        <StatTile
          label="Vault"
          value={summary ? (summary.vault_attached ? 'Attached' : 'Detached') : '…'}
          hint={summary && !summary.vault_attached ? 'Set SECOND_BRAIN_VAULT_DIR' : undefined}
        />
        <StatTile label="Papers in vault" value={summary ? String(summary.in_vault) : '…'} />
        <StatTile label="Waiting to import" value={summary ? String(summary.staged) : '…'} empty={summary?.staged === 0} />
        <StatTile
          label="Needs attention"
          value={summary ? String(summary.needs_attention) : '…'}
          hint="Failed or rejected imports, or an AI title mismatch"
          empty={summary?.needs_attention === 0}
        />
      </div>

      <PaperSearchPanel onStaged={reloadLedger} />

      <div className="mb-5 grid gap-5 xl:grid-cols-2">
        <UploadForm onUploaded={() => void load()} />
        <VaultRunsPanel isAdmin={isAdmin} onImportFinished={reloadLedger} />
      </div>

      <section
        className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]"
        aria-labelledby="sb-ledger-heading"
      >
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 id="sb-ledger-heading" className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
              Provenance ledger
            </h2>
            <p className="mt-0.5 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)]">
              {filtered.length} of {ledger?.items.length ?? 0}
            </p>
          </div>
          <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={() => void load()} disabled={loading}>
            {loading ? 'Loading…' : 'Refresh'}
          </button>
        </div>

        <div className="mb-4 grid gap-3 sm:grid-cols-[2fr_1fr_1fr]">
          <div>
            <label className="form-label" htmlFor="sb-search">Search</label>
            <input id="sb-search" className="form-control" placeholder="Title, DOI, or reviewer" value={query} onChange={(event) => setQuery(event.target.value)} />
          </div>
          <div>
            <label className="form-label" htmlFor="sb-source">Source</label>
            <select id="sb-source" className="form-select" value={source} onChange={(event) => setSource(event.target.value)}>
              <option value="all">All sources</option>
              <option value="crawl">Reference crawl</option>
              <option value="ai_crawl">AI paper search</option>
              <option value="manual_upload">Upload</option>
              <option value="pre_existing">Pre-existing</option>
            </select>
          </div>
          <div>
            <label className="form-label" htmlFor="sb-status">Status</label>
            <select id="sb-status" className="form-select" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="all">All statuses</option>
              <option value="staged">Staged</option>
              <option value="import_failed">Import failed</option>
              <option value="in_vault">In vault</option>
              <option value="rejected">Rejected</option>
            </select>
          </div>
        </div>

        {error ? (
          <p role="alert" className="text-[0.875rem] text-[var(--conflict)]">{error}</p>
        ) : loading && !ledger ? (
          <p className="text-[0.875rem] text-[var(--text-3)]">Loading the ledger…</p>
        ) : filtered.length === 0 ? (
          <EmptyState title="No paper matches those filters" copy="Clear the search or set the filters back to all." />
        ) : (
          <>
            <div className="hidden grid-cols-[3rem_minmax(0,1fr)_6rem_10rem_6rem] gap-x-4 border-b border-[var(--line)] px-2 pb-2 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.08em] text-[var(--text-3)] lg:grid">
              <span>Year</span>
              <span>Paper</span>
              <span>Source</span>
              <span>Reviewed by</span>
              <span>Status</span>
            </div>
            <ul className="mb-0 divide-y divide-[var(--line)]">
              {filtered.map((paper) => (
                <LedgerRow key={paper.key} paper={paper} onChanged={reloadLedger} />
              ))}
            </ul>
          </>
        )}
      </section>
    </>
  )
}
