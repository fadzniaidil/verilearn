import { readApiError } from './errors'
export type KnowledgeGraphNode = {
  id: string
  node_type: 'thesis' | 'version' | 'claim' | 'citation' | 'reference' | 'research_paper' | 'verification'
  label: string
  status: string | null
  confidence: number | null
  requires_human_review: boolean
  metadata: Record<string, unknown>
}

export type KnowledgeGraphEdge = {
  source: string
  target: string
  relationship: string
}

export type ThesisKnowledgeGraph = {
  submission_id: string
  thesis_version_id: string
  title: string
  student_id: string
  student_name: string
  nodes: KnowledgeGraphNode[]
  edges: KnowledgeGraphEdge[]
  node_counts: Record<string, number>
  review_required_count: number
  notice: string
}

export async function fetchThesisKnowledgeGraph(
  submissionId: string,
): Promise<ThesisKnowledgeGraph> {
  const response = await fetch(`/api/submissions/${submissionId}/knowledge-graph`, {
    credentials: 'same-origin',
  })
  if (!response.ok) {
    throw new Error(await readApiError(response, `Knowledge graph request failed with status ${response.status}`))
  }
  return response.json() as Promise<ThesisKnowledgeGraph>
}
