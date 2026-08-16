export type StudentSupervisorAssignment = {
  id: string
  student_id: string
  student_username: string
  student_name: string
  supervisor_id: string
  supervisor_username: string
  supervisor_name: string
  assigned_by_user_id: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export type AIProviderSettings = {
  provider: 'openai' | 'anthropic' | 'ollama'
  model: string
  enabled: boolean
  api_key_configured: boolean
  encryption_configured: boolean
  updated_at: string
}

export type AIProviderTestResult = {
  success: boolean
  provider: string
  model: string
  message: string
}

export async function fetchAIProviderSettings(): Promise<AIProviderSettings> {
  return parseResponse<AIProviderSettings>(await fetch('/api/admin/ai-settings'))
}

export async function saveAIProviderSettings(payload: {
  provider: 'openai' | 'anthropic' | 'ollama'; model: string; enabled: boolean; api_key?: string
}): Promise<AIProviderSettings> {
  return parseResponse<AIProviderSettings>(await fetch('/api/admin/ai-settings', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  }))
}

export async function testAIProviderConnection(): Promise<AIProviderTestResult> {
  return parseResponse<AIProviderTestResult>(await fetch('/api/admin/ai-settings/test', { method: 'POST' }))
}

export type ResearchLibraryCandidate = {
  id: string
  doi: string | null
  title: string
  authors: string[]
  journal_conference: string | null
  publication_year: number | null
  source_db: string
  oa_status: string | null
  license: string | null
  downloaded_at: string | null
  already_ingested: boolean
}

export type ResearchLibraryPaper = {
  id: string
  normalized_doi: string | null
  title: string
  authors: string[]
  journal_conference: string | null
  publication_year: number | null
  source_dbs: string[]
  oa_status: string | null
  license: string | null
  landing_page_url: string | null
  pdf_url: string | null
  ingestion_status: string
  review_status: string
  ingested_by_user_id: string
  linked_reference_count: number
  source_count: number
  created_at: string
  updated_at: string
  latest_content: ResearchLibraryContentVersion | null
}

export type ResearchLibraryContentVersion = {
  id: string
  research_library_paper_id: string
  version_number: number
  source_sha256: string | null
  source_size_bytes: number | null
  extraction_status: string
  parser_engine: string | null
  parser_warnings: string[]
  extraction_error: string | null
  created_by_user_id: string
  created_at: string
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Request failed with status ${response.status}`)
  }
  return response.json() as Promise<T>
}

export async function fetchResearchLibraryCandidates(): Promise<ResearchLibraryCandidate[]> {
  const response = await fetch('/api/admin/research-library/candidates')
  const payload = await parseResponse<{ items: ResearchLibraryCandidate[] }>(response)
  return payload.items
}

export async function fetchResearchLibraryPapers(): Promise<ResearchLibraryPaper[]> {
  const response = await fetch('/api/admin/research-library/papers')
  const payload = await parseResponse<{ items: ResearchLibraryPaper[] }>(response)
  return payload.items
}

export async function ingestCrawlerPaper(crawlerPaperId: string): Promise<ResearchLibraryPaper> {
  const response = await fetch('/api/admin/research-library/ingest', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ crawler_paper_id: crawlerPaperId }),
  })
  return parseResponse<ResearchLibraryPaper>(response)
}

export async function ingestResearchPaperContent(paperId: string): Promise<ResearchLibraryContentVersion> {
  const response = await fetch(`/api/admin/research-library/papers/${paperId}/content`, {
    method: 'POST',
  })
  return parseResponse<ResearchLibraryContentVersion>(response)
}

export async function fetchResearchPaperMarkdown(paperId: string, artifactId: string): Promise<string> {
  const response = await fetch(`/api/admin/research-library/papers/${paperId}/content/${artifactId}/markdown`)
  if (!response.ok) throw new Error(await response.text())
  return response.text()
}

export async function assignStudentToSupervisor(payload: {
  student_username: string
  supervisor_username: string
  assigned_by_username?: string
}): Promise<StudentSupervisorAssignment> {
  const response = await fetch('/api/admin/student-supervisor-assignments', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Assignment failed with status ${response.status}`)
  }

  return response.json() as Promise<StudentSupervisorAssignment>
}
