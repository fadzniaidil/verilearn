import { useMemo, useState, type ReactNode } from 'react'

/**
 * A sortable, searchable, paginated table.
 *
 * Written generically because the review workspace has several lists that grow
 * without bound — assigned submissions, the review queue, decision history —
 * and a supervisor carrying thirty students cannot scan any of them. Filtering
 * and sorting happen in the browser over rows already loaded: these lists are
 * per-supervisor and bounded by a real teaching load, so paging the API would
 * add a round trip per keystroke for no benefit. If one ever outgrows that,
 * this is the seam to move server-side.
 */
export type DataTableColumn<Row> = {
  key: string
  header: string
  /** What the cell shows. */
  render: (row: Row) => ReactNode
  /** The value sorting and searching use. Omit to exclude the column from both. */
  value?: (row: Row) => string | number | null | undefined
  /** Right-aligned headers read better for counts. */
  align?: 'left' | 'right'
  className?: string
}

const PAGE_SIZES = [10, 25, 50]

export function DataTable<Row>({
  title,
  caption,
  columns,
  rows,
  getRowId,
  isLoading = false,
  emptyState,
  noMatchCopy = 'No rows match your search.',
  searchPlaceholder = 'Search',
  initialPageSize = 10,
  initialSortKey = null,
  initialSortDirection = 'asc',
  actions,
  onRowClick,
  selectedRowId,
}: {
  title: string
  /** One line under the title. The row count is appended automatically. */
  caption?: string
  columns: DataTableColumn<Row>[]
  rows: Row[]
  getRowId: (row: Row) => string
  isLoading?: boolean
  /** Shown when there is genuinely nothing — distinct from "nothing matched". */
  emptyState: ReactNode
  noMatchCopy?: string
  searchPlaceholder?: string
  initialPageSize?: number
  /** The column and direction shown before a reviewer chooses a different sort. */
  initialSortKey?: string | null
  initialSortDirection?: 'asc' | 'desc'
  actions?: ReactNode
  onRowClick?: (row: Row) => void
  selectedRowId?: string | null
}) {
  const [query, setQuery] = useState('')
  const [sortKey, setSortKey] = useState<string | null>(initialSortKey)
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>(initialSortDirection)
  const [pageSize, setPageSize] = useState(initialPageSize)
  const [page, setPage] = useState(1)

  const searchable = useMemo(() => columns.filter((column) => column.value), [columns])

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    if (!needle) return rows
    return rows.filter((row) =>
      searchable.some((column) =>
        String(column.value?.(row) ?? '')
          .toLowerCase()
          .includes(needle),
      ),
    )
  }, [rows, query, searchable])

  const sorted = useMemo(() => {
    const column = columns.find((candidate) => candidate.key === sortKey)
    if (!column?.value) return filtered
    // Copied before sorting: `rows` is the caller's array and reordering it in
    // place would mutate their state.
    return [...filtered].sort((left, right) => {
      const a = column.value!(left)
      const b = column.value!(right)
      // Missing values sort last in both directions - "unknown" is not "lowest".
      if (a == null && b == null) return 0
      if (a == null) return 1
      if (b == null) return -1
      const comparison =
        typeof a === 'number' && typeof b === 'number'
          ? a - b
          : String(a).localeCompare(String(b), undefined, { numeric: true })
      return sortDirection === 'asc' ? comparison : -comparison
    })
  }, [filtered, columns, sortKey, sortDirection])

  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize))
  /* Clamped during render rather than in an effect: after a search narrows the
     results, page 4 of 1 would otherwise paint an empty table for a frame and
     read as "no results". */
  const currentPage = Math.min(page, pageCount)
  const start = (currentPage - 1) * pageSize
  const visible = sorted.slice(start, start + pageSize)

  function toggleSort(column: DataTableColumn<Row>) {
    if (!column.value) return
    if (sortKey === column.key) {
      setSortDirection((current) => (current === 'asc' ? 'desc' : 'asc'))
      return
    }
    setSortKey(column.key)
    setSortDirection('asc')
  }

  const headingId = `data-table-${title.replace(/\W+/g, '-').toLowerCase()}`

  return (
    <section
      className="data-table rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-1)]"
      aria-labelledby={headingId}
    >
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] px-5 py-4">
        <div className="min-w-0">
          <h2
            id={headingId}
            className="font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold tracking-tight text-[var(--text)]"
          >
            {title}
          </h2>
          <p className="mt-0.5 text-[0.8125rem] text-[var(--text-2)]">
            {caption ? `${caption} · ` : ''}
            {/* Both numbers when a search is active: "8 of 31" tells the
                supervisor their filter is hiding things, which a bare "8" does
                not. */}
            {filtered.length === rows.length
              ? `${rows.length} ${rows.length === 1 ? 'row' : 'rows'}`
              : `${filtered.length} of ${rows.length} rows`}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <label className="sr-only" htmlFor={`${headingId}-search`}>
            {searchPlaceholder}
          </label>
          <input
            id={`${headingId}-search`}
            type="search"
            className="mb-0 w-[12rem] rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[0.8125rem] text-[var(--text)] focus:border-[var(--signal)] focus:outline-none focus:ring-2 focus:ring-[var(--signal-bg)]"
            placeholder={searchPlaceholder}
            value={query}
            onChange={(event) => {
              // Reset here rather than in an effect: narrowing the results while
              // sitting on page 4 must not leave the reader on a page that no
              // longer exists, and doing it on the event keeps the table a pure
              // function of its state.
              setQuery(event.target.value)
              setPage(1)
            }}
          />
          <label className="sr-only" htmlFor={`${headingId}-page-size`}>
            Rows per page
          </label>
          <select
            id={`${headingId}-page-size`}
            className="mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-2 py-2 text-[0.8125rem] text-[var(--text-2)]"
            value={pageSize}
            onChange={(event) => {
              setPageSize(Number(event.target.value))
              setPage(1)
            }}
          >
            {PAGE_SIZES.map((size) => (
              <option key={size} value={size}>
                {size} / page
              </option>
            ))}
          </select>
          {actions}
        </div>
      </header>

      {isLoading && rows.length === 0 ? (
        <p className="px-5 py-5 text-[0.875rem] text-[var(--text-2)]" role="status">
          Loading…
        </p>
      ) : rows.length === 0 ? (
        <div className="px-5 py-5">{emptyState}</div>
      ) : (
        <>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[48rem] border-collapse text-left">
              <thead>
                <tr className="border-b border-[var(--line)] bg-[var(--surface-sunken)]">
                  {columns.map((column) => {
                    const isSorted = sortKey === column.key
                    return (
                      <th
                        key={column.key}
                        scope="col"
                        aria-sort={
                          !column.value
                            ? undefined
                            : isSorted
                              ? sortDirection === 'asc'
                                ? 'ascending'
                                : 'descending'
                              : 'none'
                        }
                        className={`px-4 py-2.5 font-[family-name:var(--font-mono)] text-[0.6875rem] font-medium uppercase tracking-[0.12em] text-[var(--text-3)] ${
                          column.align === 'right' ? 'text-right' : ''
                        }`}
                      >
                        {column.value ? (
                          <button
                            type="button"
                            onClick={() => toggleSort(column)}
                            className="cursor-pointer uppercase tracking-[0.12em] text-[var(--text-3)] transition-colors duration-[var(--dur)] hover:text-[var(--text)]"
                          >
                            {column.header}
                            <span aria-hidden="true">
                              {isSorted ? (sortDirection === 'asc' ? ' ↑' : ' ↓') : ' ↕'}
                            </span>
                          </button>
                        ) : (
                          column.header
                        )}
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {visible.map((row) => {
                  const id = getRowId(row)
                  return (
                    <tr
                      key={id}
                      onClick={onRowClick ? () => onRowClick(row) : undefined}
                      className={`border-b border-[var(--line)] align-top transition-colors duration-[var(--dur)] last:border-b-0 ${
                        onRowClick ? 'cursor-pointer hover:bg-[var(--surface-sunken)]' : ''
                      } ${selectedRowId === id ? 'bg-[var(--signal-bg)]' : ''}`}
                    >
                      {columns.map((column) => (
                        <td
                          key={column.key}
                          className={`px-4 py-3.5 ${column.align === 'right' ? 'text-right' : ''} ${
                            column.className ?? ''
                          }`}
                        >
                          {column.render(row)}
                        </td>
                      ))}
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {visible.length === 0 && (
            <p className="px-5 py-5 text-[0.875rem] text-[var(--text-2)]" role="status">
              {noMatchCopy}
            </p>
          )}

          <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--line)] px-5 py-3">
            <p className="mb-0 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
              {sorted.length === 0
                ? 'No rows'
                : `${start + 1}–${Math.min(start + pageSize, sorted.length)} of ${sorted.length}`}
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                className="btn btn-outline-dark btn-sm mb-0"
                disabled={currentPage <= 1}
                onClick={() => setPage(currentPage - 1)}
              >
                Previous
              </button>
              <span className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-2)]">
                Page {currentPage} of {pageCount}
              </span>
              <button
                type="button"
                className="btn btn-outline-dark btn-sm mb-0"
                disabled={currentPage >= pageCount}
                onClick={() => setPage(currentPage + 1)}
              >
                Next
              </button>
            </div>
          </footer>
        </>
      )}
    </section>
  )
}
