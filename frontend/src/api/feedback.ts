import { readApiError } from './errors'
export type FeedbackIssue = {
  reference_id: string | null
  citation_or_reference: string
  issue: string
  evidence: string
}

export type StudentFeedbackDetail = {
  id: string
  student_id: string
  submission_id: string
  expert_decision_id: string | null
  risk_assessment_id: string | null
  decision_status: string
  summary: string
  issues: FeedbackIssue[]
  revision_suggestions: string[]
  created_at: string
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(await readApiError(response, `Request failed with status ${response.status}`))
  }

  return response.json() as Promise<T>
}

export async function fetchStudentFeedback(
  studentId: string,
): Promise<StudentFeedbackDetail[]> {
  const response = await fetch(`/api/students/${studentId}/feedback`)
  const payload = await parseResponse<{
    student_id: string
    feedback: StudentFeedbackDetail[]
  }>(response)

  return payload.feedback
}
