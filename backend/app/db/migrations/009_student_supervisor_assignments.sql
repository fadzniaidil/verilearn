CREATE TABLE IF NOT EXISTS student_supervisor_assignments (
  id TEXT PRIMARY KEY,
  student_id TEXT NOT NULL REFERENCES users(id),
  supervisor_id TEXT NOT NULL REFERENCES users(id),
  assigned_by_user_id TEXT NULL REFERENCES users(id),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (student_id, supervisor_id)
);

CREATE INDEX IF NOT EXISTS student_supervisor_assignments_student_idx
ON student_supervisor_assignments (student_id);

CREATE INDEX IF NOT EXISTS student_supervisor_assignments_supervisor_idx
ON student_supervisor_assignments (supervisor_id);

CREATE INDEX IF NOT EXISTS student_supervisor_assignments_active_idx
ON student_supervisor_assignments (is_active);

INSERT INTO student_supervisor_assignments (
  id,
  student_id,
  supervisor_id,
  assigned_by_user_id
)
SELECT
  'demo-student-supervisor-assignment',
  student.id,
  supervisor.id,
  admin.id
FROM users student
JOIN users supervisor ON supervisor.username = 'supervisor'
LEFT JOIN users admin ON admin.username = 'admin'
WHERE student.username = 'student'
ON CONFLICT (student_id, supervisor_id) DO UPDATE
SET is_active = TRUE,
    updated_at = NOW();
