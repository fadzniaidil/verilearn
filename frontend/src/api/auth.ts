import { readApiError } from './errors'
export type UserRole =
  | 'student'
  | 'supervisor'
  | 'admin'
  | 'examiner'
  | 'programme_coordinator'

export type AuthUser = {
  id: string
  username: string
  name: string
  email: string
  role: UserRole
}

export type AuthSession = {
  user: AuthUser
  permissions: string[]
  landing_page: string
}

export async function login(
  username: string,
  password: string,
): Promise<AuthSession> {
  const response = await fetch('/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ username, password }),
  })

  if (!response.ok) {
    throw new Error(await readApiError(response, `Login failed with status ${response.status}`))
  }

  return response.json() as Promise<AuthSession>
}
