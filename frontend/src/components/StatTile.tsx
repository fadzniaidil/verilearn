/**
 * A single number with its label. `hint` carries the unit or the qualifier so
 * the value itself stays one glanceable token. When there is nothing to report
 * the tile goes quiet rather than shouting "None" in full contrast — four empty
 * tiles at full weight read as four problems.
 */
export function StatTile({
  label,
  value,
  hint,
  empty = false,
}: {
  label: string
  value: string
  hint?: string
  empty?: boolean
}) {
  return (
    <div className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] px-4 py-4 shadow-[var(--shadow-1)]">
      <p className="text-[0.8125rem] text-[var(--text-2)]">{label}</p>
      <p
        className={`mt-1 font-[family-name:var(--font-ui)] text-2xl font-semibold tracking-tight ${
          empty ? 'text-[var(--text-3)]' : 'text-[var(--text)]'
        }`}
      >
        {value}
      </p>
      {hint && (
        <p className="mt-1 font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.1em] text-[var(--text-3)]">
          {hint}
        </p>
      )}
    </div>
  )
}
