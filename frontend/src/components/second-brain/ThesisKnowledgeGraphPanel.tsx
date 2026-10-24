import { useMemo, useState } from 'react'

import type { KnowledgeGraphNode, ThesisKnowledgeGraph } from '../../api/secondBrain'

const laneOrder: KnowledgeGraphNode['node_type'][] = [
  'thesis',
  'version',
  'claim',
  'citation',
  'reference',
  'research_paper',
  'verification',
]

const nodeColors: Record<KnowledgeGraphNode['node_type'], string> = {
  thesis: '#68d391',
  version: '#f6df68',
  claim: '#ff8f55',
  citation: '#43c7e8',
  reference: '#21b9da',
  research_paper: '#67d48c',
  verification: '#ffd761',
}

const GRAPH_WIDTH = 1440
const GRAPH_HEIGHT = 850
const MAX_NODES_PER_TYPE = 14
const clusterCenters: Record<KnowledgeGraphNode['node_type'], [number, number]> = {
  thesis: [710, 400],
  version: [385, 380],
  claim: [610, 650],
  citation: [1020, 310],
  reference: [1110, 560],
  research_paper: [765, 210],
  verification: [275, 645],
}

function shortenLabel(label: string, limit = 24) {
  return label.length > limit ? `${label.slice(0, limit - 1)}…` : label
}

function displayValue(value: unknown): string {
  if (Array.isArray(value)) return value.map((item) => String(item).replaceAll('_', ' ')).join(', ') || 'None'
  return String(value).replaceAll('_', ' ')
}

export function ThesisKnowledgeGraphPanel(props: {
  graph: ThesisKnowledgeGraph | null
  isLoading: boolean
  onClose?: () => void
}) {
  const [reviewOnly, setReviewOnly] = useState(false)
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null)
  const visibleNodes = useMemo(
    () => (props.graph?.nodes ?? []).filter((node) => !reviewOnly || node.requires_human_review),
    [props.graph, reviewOnly],
  )
  const displayedNodes = useMemo(
    () => laneOrder.flatMap((type) => visibleNodes.filter((node) => node.node_type === type).slice(0, MAX_NODES_PER_TYPE)),
    [visibleNodes],
  )
  const visibleIds = useMemo(() => new Set(displayedNodes.map((node) => node.id)), [displayedNodes])
  const selectedNode = props.graph?.nodes.find((node) => node.id === selectedNodeId) ?? null
  const selectedEdges = props.graph?.edges.filter((edge) =>
    selectedNode && (edge.source === selectedNode.id || edge.target === selectedNode.id) &&
    visibleIds.has(edge.source) && visibleIds.has(edge.target),
  ) ?? []
  const nodeLabels = new Map(props.graph?.nodes.map((node) => [node.id, node.label]) ?? [])
  const nodeDegrees = useMemo(() => {
    const degrees = new Map<string, number>()
    props.graph?.edges.forEach((edge) => {
      degrees.set(edge.source, (degrees.get(edge.source) ?? 0) + 1)
      degrees.set(edge.target, (degrees.get(edge.target) ?? 0) + 1)
    })
    return degrees
  }, [props.graph])
  const positionedNodes = useMemo(() => {
    const result = new Map<string, { node: KnowledgeGraphNode; x: number; y: number; radius: number }>()
    laneOrder.forEach((type) => {
      const typeNodes = displayedNodes.filter((node) => node.node_type === type)
      typeNodes.forEach((node, nodeIndex) => {
        const [centerX, centerY] = clusterCenters[type]
        const angle = nodeIndex * 2.39996 + laneOrder.indexOf(type) * 0.61
        const ring = nodeIndex === 0 ? 0 : 72 + Math.sqrt(nodeIndex) * 52
        const degree = nodeDegrees.get(node.id) ?? 0
        result.set(node.id, {
          node,
          x: centerX + Math.cos(angle) * ring,
          y: centerY + Math.sin(angle) * ring * 0.72,
          radius: Math.min(64, 24 + Math.sqrt(degree + 1) * 8),
        })
      })
    })
    return result
  }, [displayedNodes, nodeDegrees])

  if (props.isLoading) return <div className="card"><div className="card-body p-4">Building thesis relationship graph…</div></div>
  if (!props.graph) return null

  return (
    <section className="card" aria-labelledby="second-brain-heading">
      <div className="card-header card-heading d-flex justify-content-between align-items-start gap-3">
        <div>
          <p className="text-xs text-uppercase text-secondary mb-1">VERILEARN second brain</p>
          <h2 className="h5 mb-1" id="second-brain-heading">{props.graph.title}</h2>
          <p className="text-sm text-secondary mb-0">Thesis → version → claims → citations → references → verification</p>
        </div>
        {props.onClose && <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={props.onClose}>Close</button>}
      </div>
      <div className="card-body">
        <div className="alert alert-info" role="note">{props.graph.notice}</div>
        <div className="d-flex flex-wrap gap-2 mb-3">
          {laneOrder.map((type) => <span className="badge bg-gradient-secondary" key={type}>{type}: {props.graph?.node_counts[type] ?? 0}</span>)}
          <span className="badge bg-danger">review: {props.graph.review_required_count}</span>
        </div>
        <button className="btn btn-outline-dark btn-sm mb-3" type="button" onClick={() => setReviewOnly((value) => !value)}>
          {reviewOnly ? 'Show complete graph' : 'Show review relationships only'}
        </button>
        {displayedNodes.length < visibleNodes.length && <p className="text-xs text-secondary mb-2">Showing {displayedNodes.length} of {visibleNodes.length} nodes, balanced across evidence types for readability.</p>}
        <div className="second-brain-map" role="group" aria-label="Interactive thesis evidence node graph">
          <svg className="second-brain-graph" viewBox={`0 0 ${GRAPH_WIDTH} ${GRAPH_HEIGHT}`} role="img" aria-labelledby="graph-title graph-description">
            <title id="graph-title">Thesis evidence relationship graph</title>
            <desc id="graph-description">Select a node in the organic network to inspect its evidence and relationships.</desc>
            <defs>
              <filter id="node-shadow" x="-40%" y="-40%" width="180%" height="180%"><feDropShadow dx="0" dy="4" stdDeviation="5" floodColor="#23404c" floodOpacity=".18" /></filter>
              <marker id="edge-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke" /></marker>
            </defs>
            {props.graph.edges.map((edge, index) => {
              const source = positionedNodes.get(edge.source)
              const target = positionedNodes.get(edge.target)
              if (!source || !target) return null
              const dx = target.x - source.x
              const dy = target.y - source.y
              const length = Math.hypot(dx, dy) || 1
              const startX = source.x + dx / length * source.radius
              const startY = source.y + dy / length * source.radius
              const endX = target.x - dx / length * (target.radius + 7)
              const endY = target.y - dy / length * (target.radius + 7)
              const color = nodeColors[source.node.node_type]
              return (
                <g key={`${edge.source}-${edge.target}-${index}`}>
                  <line x1={startX} y1={startY} x2={endX} y2={endY} className="graph-edge" style={{ stroke: color }} markerEnd="url(#edge-arrow)" />
                  <text x={(startX + endX) / 2} y={(startY + endY) / 2 - 5} textAnchor="middle" className="graph-edge-label">{edge.relationship.replaceAll('_', ' ')}</text>
                </g>
              )
            })}
            {[...positionedNodes.values()].map(({ node, x, y, radius }) => {
              const selected = selectedNodeId === node.id
              return (
                <g className={`graph-node ${node.requires_human_review ? 'needs-review' : ''} ${selected ? 'selected' : ''}`} key={node.id} transform={`translate(${x} ${y})`} role="button" tabIndex={0} aria-label={`${node.node_type}: ${node.label}`} onClick={() => setSelectedNodeId(node.id)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') setSelectedNodeId(node.id) }}>
                  <circle r={radius} fill={nodeColors[node.node_type]} className="graph-node-core" />
                  {node.requires_human_review && <circle r={radius + 5} className="graph-node-review-ring" />}
                  <text y="-3" textAnchor="middle" className="graph-node-label">{shortenLabel(node.label, radius > 45 ? 22 : 14)}</text>
                  <text y="13" textAnchor="middle" className="graph-node-meta">{node.node_type.replace('_', ' ')}</text>
                </g>
              )
            })}
          </svg>
        </div>
        {selectedNode && (
          <section className="graph-inspector mt-4" aria-label="Selected evidence details">
            <div className="graph-inspector-heading">
              <div>
                <span className="graph-inspector-kind">{selectedNode.node_type.replaceAll('_', ' ')}</span>
                <h3>{selectedNode.label}</h3>
              </div>
              {selectedNode.requires_human_review && <span className="graph-inspector-review">Needs supervisor review</span>}
            </div>
            {selectedNode.metadata.explanation != null && String(selectedNode.metadata.explanation).trim() && (
              <p className="graph-inspector-explanation">{String(selectedNode.metadata.explanation)}</p>
            )}
            <dl className="graph-inspector-facts">
              {Object.entries(selectedNode.metadata)
                .filter(([key, value]) => key !== 'explanation' && value !== null && value !== '')
                .slice(0, 3)
                .map(([key, value]) => (
                  <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{displayValue(value)}</dd></div>
                ))}
            </dl>
            {selectedEdges.length > 0 && (
              <div className="graph-inspector-links">
                <h4>Connected evidence</h4>
                <ul>
                  {selectedEdges.map((edge, index) => {
                    const otherId = edge.source === selectedNode.id ? edge.target : edge.source
                    return <li key={`${edge.source}-${edge.relationship}-${edge.target}-${index}`}><span>{edge.relationship.replaceAll('_', ' ')}</span><strong>{nodeLabels.get(otherId) ?? 'Related item'}</strong></li>
                  })}
                </ul>
              </div>
            )}
            {Object.keys(selectedNode.metadata).length > 3 && (
              <details className="graph-inspector-raw">
                <summary>Technical details</summary>
                <dl>
                  {Object.entries(selectedNode.metadata)
                    .filter(([key, value]) => key !== 'explanation' && value !== null && value !== '')
                    .slice(3)
                    .map(([key, value]) => <div key={key}><dt>{key.replaceAll('_', ' ')}</dt><dd>{displayValue(value)}</dd></div>)}
                  <div><dt>Record ID</dt><dd>{selectedNode.id}</dd></div>
                </dl>
              </details>
            )}
          </section>
        )}
      </div>
    </section>
  )
}
