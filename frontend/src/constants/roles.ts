import type { UserRole } from '../api/auth'

export type RoleOption = {
  role: UserRole
  title: string
  description: string
  accent: string
  initials: string
  demoUsername: string
  demoPassword: string
}

export const roleOptions: RoleOption[] = [
  {
    role: 'student',
    title: 'Student',
    description: 'Upload thesis versions, run checks, and read feedback.',
    accent: 'role-accent-student',
    initials: 'ST',
    demoUsername: 'student',
    demoPassword: 'Student@123',
  },
  {
    role: 'supervisor',
    title: 'Supervisor',
    description: 'Review routed cases and record expert decisions.',
    accent: 'role-accent-supervisor',
    initials: 'SV',
    demoUsername: 'supervisor',
    demoPassword: 'Supervisor@123',
  },
  {
    role: 'admin',
    title: 'Admin',
    description: 'Manage roles, permissions, settings, and audit views.',
    accent: 'role-accent-admin',
    initials: 'AD',
    demoUsername: 'admin',
    demoPassword: 'Admin@123',
  },
  {
    role: 'examiner',
    title: 'Examiner',
    description: 'Inspect evidence and rubric outcomes without final override.',
    accent: 'role-accent-examiner',
    initials: 'EX',
    demoUsername: 'examiner',
    demoPassword: 'Examiner@123',
  },
  {
    role: 'programme_coordinator',
    title: 'Coordinator',
    description: 'Track programme workload, reports, and review coverage.',
    accent: 'role-accent-coordinator',
    initials: 'PC',
    demoUsername: 'coordinator',
    demoPassword: 'Coordinator@123',
  },
]

export const roleLabels: Record<UserRole, string> = {
  student: 'Student',
  supervisor: 'Supervisor',
  admin: 'Admin',
  examiner: 'Examiner',
  programme_coordinator: 'Programme Coordinator',
}

export function getRoleOption(role: UserRole): RoleOption {
  return roleOptions.find((option) => option.role === role) ?? roleOptions[0]
}
