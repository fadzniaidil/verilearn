import { readApiError } from './errors'

/** One paper in the Second Brain provenance ledger. */
export type LedgerPaper = {
  key: string
  title: string
  doi: string | null
  year: number | null
  source: 'crawl' | 'ai_crawl' | 'manual_upload' | 'pre_existing'
  review: 'human_approval' | 'human_upload' | 'not_recorded'
  reviewer_name: string | null
  status: 'staged' | 'import_failed' | 'imported' | 'rejected' | 'in_vault'
  status_reason: string | null
  added_at: string | null
  imported_at: string | null
  license: string | null
  source_url: string | null
  original_filename: string | null
  submission_id: string | null
  submission_title: string | null
  staging_id: string | null
  vault_note: string | null
  vault_review_status: string | null
  ai_check_status: 'pending' | 'consistent' | 'uncertain' | 'mismatch' | 'unavailable' | null
  ai_check: {
    reason?: string
    reasons?: string[]
    identified_title?: string | null
    confidence?: number
    title_found?: boolean
    doi_found?: boolean | null
    year_found?: boolean | null
  } | null
}

export async function rerunAiCheck(stagingId: string): Promise<void> {
  const response = await fetch(`/api/second-brain/staging/${stagingId}/ai-check`, { method: 'POST' })
  if (!response.ok) throw new Error(await readApiError(response, 'Could not run the AI check.'))
}

export type SecondBrainLedger = {
  summary: {
    vault_attached: boolean
    in_vault: number
    staged: number
    needs_attention: number
    by_source: Record<string, number>
  }
  items: LedgerPaper[]
}

export async function fetchSecondBrainLedger(): Promise<SecondBrainLedger> {
  const response = await fetch('/api/second-brain/papers')
  if (!response.ok) throw new Error(await readApiError(response, 'Could not load the Second Brain ledger.'))
  return response.json() as Promise<SecondBrainLedger>
}

export async function uploadToSecondBrain(payload: {
  file: File
  title: string
  doi: string
  year: string
}): Promise<void> {
  const form = new FormData()
  form.append('file', payload.file)
  form.append('title', payload.title)
  if (payload.doi.trim()) form.append('doi', payload.doi.trim())
  if (payload.year.trim()) form.append('year', payload.year.trim())
  const response = await fetch('/api/second-brain/uploads', { method: 'POST', body: form })
  if (!response.ok) throw new Error(await readApiError(response, 'Upload failed.'))
}

export type VaultCommand = 'import-staged' | 'audit' | 'validate' | 'sync'

/** One run of the vault's own CLI, started from VERILEARN. */
export type VaultRun = {
  id: string
  command: VaultCommand
  status: 'queued' | 'running' | 'succeeded' | 'failed'
  exit_code: number | null
  output_tail: string | null
  summary_json: Record<string, unknown>
  created_at: string
  started_at: string | null
  finished_at: string | null
  requested_by_name: string | null
}

export async function fetchVaultRuns(): Promise<VaultRun[]> {
  const response = await fetch('/api/second-brain/runs')
  if (!response.ok) throw new Error(await readApiError(response, 'Could not load vault runs.'))
  const payload = (await response.json()) as { items: VaultRun[] }
  return payload.items
}

export async function startVaultRun(command: VaultCommand): Promise<VaultRun> {
  const response = await fetch('/api/second-brain/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ command }),
  })
  if (!response.ok) throw new Error(await readApiError(response, 'Could not start the run.'))
  return response.json() as Promise<VaultRun>
}
