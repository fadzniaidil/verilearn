-- Database-backed application navigation. Routes point to known frontend page
-- keys; they do not permit executable code or arbitrary component imports.
CREATE TABLE navigation_items (
  id UUID PRIMARY KEY,
  label VARCHAR(80) NOT NULL,
  route VARCHAR(120) NOT NULL UNIQUE,
  page_key VARCHAR(80) NOT NULL,
  icon VARCHAR(40) NOT NULL DEFAULT 'circle',
  permission VARCHAR(120),
  allowed_roles TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
  sort_order INTEGER NOT NULL DEFAULT 0 CHECK (sort_order >= 0),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CHECK (route ~ '^/[a-z0-9][a-z0-9/-]*$'),
  CHECK (page_key ~ '^[a-z][a-z0-9_-]*$')
);

CREATE INDEX navigation_items_active_order_idx
ON navigation_items (is_active, sort_order, label);

INSERT INTO navigation_items
  (id, label, route, page_key, icon, permission, allowed_roles, sort_order)
VALUES
  ('10000000-0000-0000-0000-000000000001', 'Dashboard', '/dashboard', 'dashboard', 'dashboard', 'dashboard:view', ARRAY['student','supervisor','admin','examiner','programme_coordinator'], 10),
  ('10000000-0000-0000-0000-000000000002', 'Student workspace', '/student', 'student', 'document', 'submission:create', ARRAY['student'], 20),
  ('10000000-0000-0000-0000-000000000003', 'Supervisor review', '/supervisor', 'supervisor', 'review', 'review_queue:view', ARRAY['supervisor'], 30),
  ('10000000-0000-0000-0000-000000000004', 'Administration', '/admin', 'admin', 'users', 'users:manage', ARRAY['admin'], 40),
  ('10000000-0000-0000-0000-000000000005', 'Menu management', '/admin/menus', 'menu-management', 'menu', 'settings:manage', ARRAY['admin'], 50),
  ('10000000-0000-0000-0000-000000000006', 'Examiner review', '/examiner', 'examiner', 'rubric', 'rubric:view', ARRAY['examiner'], 60),
  ('10000000-0000-0000-0000-000000000007', 'Programme reports', '/coordinator', 'coordinator', 'report', 'reports:view', ARRAY['programme_coordinator'], 70);
