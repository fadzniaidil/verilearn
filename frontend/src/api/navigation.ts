import { readApiError } from './errors'

import type { UserRole } from './auth'

export type NavigationItem = {
  id: string
  label: string
  route: string
  page_key: string
  icon: string
  permission: string | null
  allowed_roles: UserRole[]
  sort_order: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export type NavigationItemInput = Omit<NavigationItem, 'id' | 'created_at' | 'updated_at'>

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(await readApiError(response, `Request failed: ${response.status}`))
  return response.json() as Promise<T>
}

export function fetchNavigationItems(role?: UserRole, includeInactive = false) {
  const query = new URLSearchParams()
  if (role) query.set('role', role)
  if (includeInactive) query.set('include_inactive', 'true')
  return fetch(`/api/navigation/items?${query}`).then((response) => parse<NavigationItem[]>(response))
}

export function createNavigationItem(payload: NavigationItemInput) {
  return fetch('/api/navigation/items', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then((response) => parse<NavigationItem>(response))
}

export function updateNavigationItem(id: string, payload: NavigationItemInput) {
  return fetch(`/api/navigation/items/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  }).then((response) => parse<NavigationItem>(response))
}
