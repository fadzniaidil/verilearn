-- Sidebar entry for Second Brain management (admin and supervisor).
INSERT INTO navigation_items
  (id, label, route, page_key, icon, permission, allowed_roles, sort_order)
VALUES
  ('10000000-0000-0000-0000-000000000009', 'Second Brain', '/second-brain',
   'second-brain', 'document', 'research_library:view', ARRAY['supervisor','admin'], 36)
ON CONFLICT (route) DO UPDATE SET
  label = EXCLUDED.label,
  page_key = EXCLUDED.page_key,
  icon = EXCLUDED.icon,
  permission = EXCLUDED.permission,
  allowed_roles = EXCLUDED.allowed_roles,
  sort_order = EXCLUDED.sort_order,
  is_active = TRUE,
  updated_at = NOW();
