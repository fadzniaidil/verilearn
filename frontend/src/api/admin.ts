export type StudentSupervisorAssignment = {
  id: string
  student_id: string
  student_username: string
  student_name: string
  supervisor_id: string
  supervisor_username: string
  supervisor_name: string
  assigned_by_user_id: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export async function assignStudentToSupervisor(payload: {
  student_username: string
  supervisor_username: string
  assigned_by_username?: string
}): Promise<StudentSupervisorAssignment> {
  const response = await fetch('/api/admin/student-supervisor-assignments', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Assignment failed with status ${response.status}`)
  }

  return response.json() as Promise<StudentSupervisorAssignment>
}
