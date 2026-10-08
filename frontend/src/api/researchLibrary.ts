import { readApiError } from './errors'
/** Status of the Obsidian research vault that backs the Second Brain. */
export type VaultStatus = {
  attached: boolean
  root: string | null
  paper_count: number
  papers_with_source_text: number
  papers_with_doi: number
  human_reviewed: number
}

export async function fetchVaultStatus(): Promise<VaultStatus> {
  const response = await fetch('/api/research-library/vault')
  if (!response.ok) {
    throw new Error(await readApiError(response, `Vault status request failed with status ${response.status}`))
  }
  return response.json() as Promise<VaultStatus>
}
