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
  | 'second-brain'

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
  /* Per-reference verdicts, keyed by reference id. A reference absent from this
     map was not judged, which is not the same as the supervisor agreeing with
     the automated check - the backend stores only what is explicitly set. */
  referenceVerdicts: Record<string, 'agree' | 'disagree' | 'unsure'>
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
  referenceVerdicts: {},
}

