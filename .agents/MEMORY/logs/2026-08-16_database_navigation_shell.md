# Database-backed navigation and application shell

## Changed files

- Added migration `017_navigation_items.sql`, navigation schemas/service/routes, and mounted the API router.
- Added the frontend navigation API, HITL-SVF logo, footer, menu-management page, and database-driven URL navigation.
- Updated `App.tsx`, shared types, and the design system for a collapsible responsive sidebar, top navbar, content region, footer, and menu editor.
- Updated `ARCHITECTURE.md`, `docs/project-plan.md`, and `MEMORY.md`.

## Summary

Navigation is no longer declared as a menu array in the frontend. PostgreSQL stores menu
labels, routes, known page keys, permissions, allowed roles, order, and active status.
The admin menu-management screen can create and edit these records. The frontend continues
to enforce the existing role permissions while synchronizing stored routes with browser
history.

## Verification

- Backend: 69 tests passed, 1 skipped.
- Frontend: TypeScript/Vite production build passed.
- Frontend: ESLint passed.
- Docker: database, backend, and frontend containers healthy/running.
- Live API returned the seeded admin navigation records.
- PostgreSQL reports 7 navigation records and 17 applied migrations.

## Remaining risks and notes

- Authentication remains the documented MVP demo profile system; production backend
  authorization must protect navigation mutation endpoints before deployment.
- Database page keys select from frontend-implemented screens. Adding an entirely new page
  still requires code, after which its menu visibility and route can be managed in the DB.
