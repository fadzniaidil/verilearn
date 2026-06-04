ALTER TABLE users
DROP CONSTRAINT IF EXISTS users_role_check;

ALTER TABLE users
ADD CONSTRAINT users_role_check
CHECK (
  role IN (
    'student',
    'supervisor',
    'admin',
    'examiner',
    'programme_coordinator'
  )
);

INSERT INTO users (id, name, email, role)
VALUES
  ('demo-student-user', 'Demo Student', 'student@hitlsvf.edu.my', 'student'),
  ('demo-supervisor-user', 'Demo Supervisor', 'supervisor@hitlsvf.edu.my', 'supervisor'),
  ('demo-admin-user', 'Demo Admin', 'admin@hitlsvf.edu.my', 'admin'),
  ('demo-examiner-user', 'Demo Examiner', 'examiner@hitlsvf.edu.my', 'examiner'),
  ('demo-coordinator-user', 'Demo Programme Coordinator', 'coordinator@hitlsvf.edu.my', 'programme_coordinator')
ON CONFLICT (email) DO UPDATE
SET
  name = EXCLUDED.name,
  role = EXCLUDED.role,
  updated_at = NOW();
