import { readApiError } from './errors'

export type MarkdownPaperSummary = {
  id: string
  title: string
  relative_path: string
  collection: string
  year: number | null
  excerpt: string
  size_bytes: number
  modified_at: string
  pdf_available: boolean
}

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(await readApiError(response, `Request failed: ${response.status}`))
  return response.json() as Promise<T>
}

export async function fetchMarkdownPapers(): Promise<MarkdownPaperSummary[]> {
  const response = await fetch('/api/research-library/markdown-papers')
  const payload = await parse<{ items: MarkdownPaperSummary[] }>(response)
  return payload.items
}

/** Original PDF, served inline; the session cookie authorises a plain link. */
export function markdownPaperPdfUrl(paperId: string, download = false): string {
  return `/api/research-library/markdown-papers/${paperId}/pdf${download ? '?download=true' : ''}`
}

export async function fetchMarkdownPaperContent(paperId: string): Promise<string> {
  const response = await fetch(`/api/research-library/markdown-papers/${paperId}`)
  if (!response.ok) throw new Error(await readApiError(response, `Request failed: ${response.status}`))
  return response.text()
}
