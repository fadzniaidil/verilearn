export function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric-box">
      <p className="text-xs text-secondary mb-1">{label}</p>
      <p className="h6 mb-0">{value}</p>
    </div>
  )
}
