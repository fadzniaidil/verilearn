import { useEffect, useState } from 'react'

import { fetchHealth } from '../api/health'
import type { ApiState } from '../types'

/**
 * Pings the backend health endpoint once on mount and tracks connectivity
 * state so the UI can show checking / connected / offline explicitly instead
 * of silently assuming the API is reachable.
 */
export function useHealthCheck(): ApiState {
  const [apiState, setApiState] = useState<ApiState>({ status: 'checking' })

  useEffect(() => {
    let isMounted = true
    fetchHealth()
      .then((data) => {
        if (isMounted) setApiState({ status: 'connected', data })
      })
      .catch((error: unknown) => {
        const detail =
          error instanceof Error ? error.message : 'Unable to reach the API'
        if (isMounted) setApiState({ status: 'offline', message: detail })
      })
    return () => {
      isMounted = false
    }
  }, [])

  return apiState
}
