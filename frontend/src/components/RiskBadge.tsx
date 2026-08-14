import { riskClasses } from '../constants/status'

/** Shows a risk-level badge with consistent color coding across pages. */
export function RiskBadge({ level, suffix = ' risk' }: { level: string; suffix?: string }) {
  return (
    <span className={`badge ${riskClasses[level] ?? 'bg-gradient-secondary'}`}>
      {level}
      {suffix}
    </span>
  )
}
