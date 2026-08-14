import type { ApiState } from '../types'

export const riskClasses: Record<string, string> = {
  low: 'bg-gradient-success',
  medium: 'bg-gradient-warning',
  high: 'bg-gradient-danger',
}

export const statusClasses: Record<ApiState['status'], string> = {
  checking: 'badge bg-gradient-secondary',
  connected: 'badge bg-gradient-success',
  offline: 'badge bg-gradient-warning',
}
