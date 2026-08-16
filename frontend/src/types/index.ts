import type { HealthResponse } from '../api/health'

export type ApiState =
  | { status: 'checking' }
  | { status: 'connected'; data: HealthResponse }
  | { status: 'offline'; message: string }

export type PageKey =
  | 'dashboard'
  | 'student'
  | 'supervisor'
  | 'admin'
  | 'examiner'
  | 'coordinator'
  | 'menu-management'
  | 'research-papers'

export type FormState = {
  title: string
  student_name: string
  student_email: string
  programme: string
  supervisor_name: string
  supervisor_email: string
}

export type DecisionFormState = {
  supervisor_name: string
  supervisor_email: string
  comments: string
}

export type AssignmentFormState = {
  student_username: string
  supervisor_username: string
}

export const initialForm: FormState = {
  title: '',
  student_name: '',
  student_email: '',
  programme: '',
  supervisor_name: '',
  supervisor_email: '',
}

export const initialDecisionForm: DecisionFormState = {
  supervisor_name: '',
  supervisor_email: '',
  comments: '',
}

export const initialAssignmentForm: AssignmentFormState = {
  student_username: 'student',
  supervisor_username: 'supervisor',
}
