import { readApiError } from './errors'

export type CrawlRelevance = 'high' | 'medium' | 'low' | 'off_topic'
export type CrawlDecision = 'pending' | 'approved' | 'rejected' | 'staged' | 'skipped_no_oa' | 'failed'
export type CrawlJobStatus = 'queued' | 'searching' | 'screening' | 'ready' | 'staging' | 'failed'

/** One search result with the AI's ranking. A ranking, never a decision. */
export type CrawlCandidate = {
  id: string
  doi: string | null
  title: string
  authors: string[]
  year: number | null
  venue: string | null
  abstract: string | null
  source_db: string | null
  landing_page_url: string | null
  oa_pdf_url: string | null
  license: string | null
  oa_status: string | null
  copy_kind: string | null
  copy_label: string | null
  ai_relevance: CrawlRelevance | null
  ai_confidence: number | null
  ai_reason: string | null
  paper_type: string | null
  decision: CrawlDecision
  staging_id: string | null
  error: string | null
}

export type CrawlJob = {
  id: string
  topic: string
  params_json: { keywords?: string[]; year_from?: number | null; year_to?: number | null }
  status: CrawlJobStatus
  query_plan_json: {
    status?: 'ai' | 'ai_disabled' | 'ai_failed'
    queries?: { query: string; purpose: string }[]
    exclude_terms?: string[]
    excluded_count?: number
  } | null
  screening_status: 'ai' | 'ai_partial' | 'ai_failed' | 'ai_disabled' | null
  ai_provider: string | null
  ai_model: string | null
  candidate_count: number
  error: string | null
  created_at: string
  finished_at: string | null
  created_by_name: string | null
}

export type CrawlJobDetail = CrawlJob & { candidates: CrawlCandidate[] }

export async function startPaperSearch(payload: {
  topic: string
  keywords: string[]
  year_from: number | null
  year_to: number | null
}): Promise<CrawlJob> {
  const response = await fetch('/api/second-brain/crawl-jobs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(await readApiError(response, 'Could not start the search.'))
  return response.json() as Promise<CrawlJob>
}

export async function fetchPaperSearches(): Promise<CrawlJob[]> {
  const response = await fetch('/api/second-brain/crawl-jobs')
  if (!response.ok) throw new Error(await readApiError(response, 'Could not load recent searches.'))
  return ((await response.json()) as { items: CrawlJob[] }).items
}

export async function fetchPaperSearch(jobId: string): Promise<CrawlJobDetail> {
  const response = await fetch(`/api/second-brain/crawl-jobs/${jobId}`)
  if (!response.ok) throw new Error(await readApiError(response, 'Could not load the search.'))
  return response.json() as Promise<CrawlJobDetail>
}

export async function decidePapers(
  jobId: string,
  decisions: { approve: string[]; reject: string[] },
): Promise<{ approved: number; rejected: number; skipped_no_oa: number; job: CrawlJobDetail }> {
  const response = await fetch(`/api/second-brain/crawl-jobs/${jobId}/decisions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decisions),
  })
  if (!response.ok) throw new Error(await readApiError(response, 'Could not record the decisions.'))
  return response.json()
}

export async function stageApprovedPapers(jobId: string): Promise<CrawlJob> {
  const response = await fetch(`/api/second-brain/crawl-jobs/${jobId}/stage`, { method: 'POST' })
  if (!response.ok) throw new Error(await readApiError(response, 'Could not stage the approved papers.'))
  return response.json() as Promise<CrawlJob>
}
