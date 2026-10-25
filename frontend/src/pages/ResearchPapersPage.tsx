import { useMemo, useState } from 'react'

import { markdownPaperPdfUrl, type MarkdownPaperSummary } from '../api/markdownPapers'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'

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
      <PageHeader
        eyebrow="Project second brain"
        title="Ingested research papers"
        copy="Browse every Markdown paper imported into VERILEARN's research collection. Content is read-only and does not constitute final academic judgement."
      />
      <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] p-5 shadow-[var(--shadow-1)]">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold text-[var(--text)]">
              Paper collection
            </h2>
            <p className="mt-0.5 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)]">
              {filtered.length} of {props.papers.length}
            </p>
          </div>
          <button
            className="btn btn-outline-dark btn-sm mb-0"
            type="button"
            onClick={props.onRefresh}
            disabled={props.isLoading}
          >
            {props.isLoading ? 'Loading…' : 'Refresh'}
          </button>
        </div>

        <div className="mb-5 grid gap-3 sm:grid-cols-[2fr_1fr]">
          <div>
            <label className="form-label" htmlFor="paper-search">Search</label>
            <input
              id="paper-search"
              className="form-control"
              placeholder="Title, abstract, or file path"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          <div>
            <label className="form-label" htmlFor="paper-year">Year</label>
            <select
              id="paper-year"
              className="form-select"
              value={year}
              onChange={(event) => setYear(event.target.value)}
            >
              <option value="all">All years</option>
              {years.map((item) => (
                <option value={item} key={item}>{item}</option>
              ))}
            </select>
          </div>
        </div>

        {props.isLoading && props.papers.length === 0 ? (
          <p className="text-[0.875rem] text-[var(--text-3)]">Loading imported papers…</p>
        ) : filtered.length === 0 ? (
          <EmptyState
            title="No paper matches those filters"
            copy={
              props.papers.length === 0
                ? 'Nothing has been ingested into the collection yet. Papers appear here once they are imported as Markdown.'
                : 'Try a shorter search term, or set the year back to all.'
            }
          />
        ) : (
          /* A library is a list, not a gallery: one row per paper, the whole
             row is the control, so 132 entries scan without 132 buttons. */
          <ul className="divide-y divide-[var(--line)] border-t border-[var(--line)]">
            {filtered.map((paper) => (
              <li key={paper.id} className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => props.onOpenPaper(paper)}
                  className="flex min-w-0 flex-1 cursor-pointer items-baseline gap-4 px-2 py-3 text-left transition-colors duration-150 hover:bg-[var(--surface-sunken)] focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--signal)]"
                >
                  <span className="w-12 shrink-0 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)]">
                    {paper.year ?? '—'}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-[family-name:var(--font-ui)] text-[0.9375rem] font-semibold text-[var(--text)]">
                      {paper.title}
                    </span>
                    <span className="mt-0.5 block truncate font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-3)]">
                      {paper.relative_path}
                    </span>
                  </span>
                </button>
                {paper.pdf_available && (
                  <a
                    href={markdownPaperPdfUrl(paper.id)}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={`Open original PDF of ${paper.title}`}
                    className="mr-2 shrink-0 rounded-md border border-[var(--line)] px-2.5 py-1 font-[family-name:var(--font-mono)] text-[0.75rem] text-[var(--text-2)] transition-colors duration-150 hover:bg-[var(--surface-sunken)] hover:text-[var(--text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--signal)]"
                  >
                    PDF
                  </a>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  )
}
