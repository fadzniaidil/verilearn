export type ResearchLibraryCataloguePaper = {
  id: string
  normalized_doi: string | null
  title: string
  authors: string[]
  journal_conference: string | null
  publication_year: number | null
  source_dbs: string[]
  oa_status: string | null
  license: string | null
  ingestion_status: string
  review_status: string
  linked_reference_count: number
  source_count: number
  content_status: string
  content_version: number | null
  parser_engine: string | null
  created_at: string
}

export async function fetchResearchLibraryCatalogue(): Promise<ResearchLibraryCataloguePaper[]> {
  const response = await fetch('/api/research-library/papers')
  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Research library request failed with status ${response.status}`)
  }
  const payload = await response.json() as { items: ResearchLibraryCataloguePaper[] }
  return payload.items
}
