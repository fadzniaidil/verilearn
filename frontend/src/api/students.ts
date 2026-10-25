import { readApiError } from './errors'
import type { SubmissionDetail } from './submissions'

export type AssignedSupervisor = {
  assignment_id: string
  supervisor_id: string
  supervisor_username: string
  supervisor_name: string
  supervisor_email: string
  /** 'main' decides on this student's submissions; 'co' advises on them. */
  role: 'main' | 'co'
  assigned_at: string
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
  }

  return response.json() as Promise<T>
}

export async function fetchAssignedSupervisors(
  studentId: string,
): Promise<AssignedSupervisor[]> {
  const response = await fetch(`/api/students/${studentId}/supervisors`)
  const payload = await parseResponse<{
    student_id: string
    supervisors: AssignedSupervisor[]
  }>(response)

  return payload.supervisors
}

export async function fetchStudentSubmissions(
  studentId: string,
): Promise<SubmissionDetail[]> {
  const response = await fetch(`/api/students/${studentId}/submissions`)
  const payload = await parseResponse<{ items: SubmissionDetail[] }>(response)
  return payload.items
}
