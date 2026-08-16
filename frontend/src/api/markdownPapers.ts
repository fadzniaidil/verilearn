export type MarkdownPaperSummary = {
  id: string
  title: string
  relative_path: string
  collection: string
  year: number | null
  excerpt: string
  size_bytes: number
  modified_at: string
}

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error((await response.text()) || `Request failed: ${response.status}`)
  return response.json() as Promise<T>
}

export async function fetchMarkdownPapers(): Promise<MarkdownPaperSummary[]> {
  const response = await fetch('/api/research-library/markdown-papers')
  const payload = await parse<{ items: MarkdownPaperSummary[] }>(response)
  return payload.items
}

export async function fetchMarkdownPaperContent(paperId: string): Promise<string> {
  const response = await fetch(`/api/research-library/markdown-papers/${paperId}`)
  if (!response.ok) throw new Error((await response.text()) || `Request failed: ${response.status}`)
  return response.text()
}
