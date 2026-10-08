import { readApiError } from './errors'
async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
  }
  return response.json() as Promise<T>
}

export type StudentSupervisorAssignment = {
  id: string
  student_id: string
  student_username: string
  student_name: string
  supervisor_id: string
  supervisor_username: string
  supervisor_name: string
  role: 'main' | 'co'
  assigned_by_user_id: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

/** Two local CLI providers, each using its own signed-in session. Neither
 *  stores a credential in this application. */
export type AIProviderSettings = {
  provider: 'claude_cli' | 'codex_cli'
  /** The active provider's model. Blank is valid for Codex: it then uses the
   *  model configured in ~/.codex/config.toml. */
  model: string
  /** The model remembered per provider, so switching back restores the right
   *  one instead of carrying the other CLI's model name across. */
  models: Record<string, string>
  enabled: boolean
  updated_at: string
}

export type AIProviderTestResult = {
  success: boolean
  provider: string
  model: string
  message: string
}

export async function fetchAIProviderSettings(): Promise<AIProviderSettings> {
  return parseResponse<AIProviderSettings>(await fetch('/api/admin/ai-settings'))
}

export async function saveAIProviderSettings(payload: {
  provider: 'claude_cli' | 'codex_cli'; model: string; enabled: boolean
}): Promise<AIProviderSettings> {
  return parseResponse<AIProviderSettings>(await fetch('/api/admin/ai-settings', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  }))
}

export async function testAIProviderConnection(): Promise<AIProviderTestResult> {
  return parseResponse<AIProviderTestResult>(await fetch('/api/admin/ai-settings/test', { method: 'POST' }))
}


export async function assignStudentToSupervisor(payload: {
  student_username: string
  supervisor_username: string
  assigned_by_username?: string
  /** Omit to let the server choose: main if the student has none yet, co
   *  otherwise. Passing 'main' when someone else already holds it is refused
   *  with 409 rather than silently displacing them. */
  role?: 'main' | 'co'
}): Promise<StudentSupervisorAssignment> {
  const response = await fetch('/api/admin/student-supervisor-assignments', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    throw new Error(await readApiError(response, `Assignment failed with status ${response.status}`))
  }

  return response.json() as Promise<StudentSupervisorAssignment>
}

/** Every assignment a student carries, retired ones included.
 *
 * Retired rows are part of the answer, not noise: they record who was
 * answerable for the student's work and when. */
export async function fetchStudentSupervisorAssignments(
  studentUsername: string,
): Promise<StudentSupervisorAssignment[]> {
  const query = new URLSearchParams({ student_username: studentUsername })
  const response = await fetch(`/api/admin/student-supervisor-assignments?${query}`)
  const payload = await parseResponse<{
    student_id: string
    student_username: string
    assignments: StudentSupervisorAssignment[]
  }>(response)

  return payload.assignments
}

/** Promote, demote, retire, or restore one assignment.
 *
 * Passing `role: 'main'` demotes whoever currently holds it, in one transaction
 * - that is the supported way to move academic authority. Demoting the main
 * supervisor on its own, or retiring them while co-supervisors remain, is
 * refused with 409 and a message naming the step that works. */
export async function updateStudentSupervisorAssignment(
  assignmentId: string,
  payload: { role?: 'main' | 'co'; is_active?: boolean },
): Promise<StudentSupervisorAssignment> {
  const response = await fetch(
    `/api/admin/student-supervisor-assignments/${assignmentId}`,
    {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )

  return parseResponse<StudentSupervisorAssignment>(response)
}
