import { useMemo, useState } from 'react'

import type { MarkdownPaperSummary } from '../api/markdownPapers'
import { PageIntro } from '../components/PageIntro'

export function ResearchPapersPage(props: {
  papers: MarkdownPaperSummary[]
  isLoading: boolean
  onRefresh: () => void
  onOpenPaper: (paper: MarkdownPaperSummary) => void
}) {
  const [query, setQuery] = useState('')
  const [year, setYear] = useState('all')
  const years = useMemo(
    () => [...new Set(props.papers.map((paper) => paper.year).filter((value): value is number => value !== null))].sort((a, b) => b - a),
    [props.papers],
  )
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    return props.papers.filter((paper) =>
      (year === 'all' || paper.year === Number(year)) &&
      (!needle || `${paper.title} ${paper.excerpt} ${paper.relative_path}`.toLowerCase().includes(needle)),
    )
  }, [props.papers, query, year])

  return (
    <>
      <PageIntro
        eyebrow="Project second brain"
        title="Ingested research papers"
        copy="Browse every Markdown paper imported into VERILEARN's research collection. Content is read-only and does not constitute final academic judgement."
      />
      <div className="card">
        <div className="card-header card-heading d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <h2 className="h5 mb-1">Paper Collection</h2>
            <p className="text-sm text-secondary mb-0">{filtered.length} of {props.papers.length} papers</p>
          </div>
          <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={props.onRefresh} disabled={props.isLoading}>
            {props.isLoading ? 'Loading…' : 'Refresh'}
          </button>
        </div>
        <div className="card-body">
          <div className="row g-3 mb-4">
            <div className="col-md-8">
              <input className="form-control" aria-label="Search research papers" placeholder="Search title, abstract, or path" value={query} onChange={(event) => setQuery(event.target.value)} />
            </div>
            <div className="col-md-4">
              <select className="form-select" aria-label="Filter by year" value={year} onChange={(event) => setYear(event.target.value)}>
                <option value="all">All years and collections</option>
                {years.map((item) => <option value={item} key={item}>{item}</option>)}
              </select>
            </div>
          </div>
          {props.isLoading && props.papers.length === 0 ? (
            <p className="text-sm text-secondary">Loading imported papers…</p>
          ) : filtered.length === 0 ? (
            <p className="text-sm text-secondary mb-0">No papers match the current filters.</p>
          ) : (
            <div className="row g-3">
              {filtered.map((paper) => (
                <div className="col-xl-4 col-md-6" key={paper.id}>
                  <article className="metric-box h-100 d-flex flex-column">
                    <div className="d-flex gap-2 mb-2">
                      <span className="badge bg-gradient-secondary">{paper.year ?? paper.collection}</span>
                      <span className="badge bg-info">Markdown</span>
                    </div>
                    <h3 className="h6">{paper.title}</h3>
                    <p className="text-xs text-secondary flex-grow-1">{paper.excerpt}</p>
                    <p className="text-xs text-secondary">{paper.relative_path}</p>
                    <button className="btn btn-outline-dark btn-sm mb-0" type="button" onClick={() => props.onOpenPaper(paper)}>Open paper</button>
                  </article>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  )
}
