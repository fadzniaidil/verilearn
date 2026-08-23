# Frontend Architecture (agent brief)

React 19 + Vite + TypeScript, Tailwind v4 configured, runtime target Node.js 26.

## Layout

```text
frontend/src/
  App.tsx          session state, API handlers, shell, markdown modal
  pages/           Login, Dashboard, Student, Supervisor, Admin, Examiner, Coordinator
  components/      RiskBadge, Metric, PageIntro, WorkflowSteps,
                   VerificationEvidenceSummary, ReviewQueueList, ReviewDetailPanel,
                   SupervisorDashboardPanel, EvidenceWorkspacePanel,
                   second-brain/ThesisKnowledgeGraphPanel, admin/AISettingsPanel
  components/student/  page-scoped student workflow panels
  api/             typed fetch wrappers, one per backend domain
  hooks/  types/  constants/  lib/
```

## Shell and navigation

Responsive collapsible sidebar + top navbar + content region + footer. Sidebar entries come
from `navigation_items` via `GET /api/navigation/items`, and the browser URL syncs with the
stored route. Admins edit menus at `/admin/menus`. Page keys are an **allow-listed frontend
mapping**: database rows select an implemented screen, they never inject executable code.

## Contracts

All server access goes through `src/api/` wrappers against the routes documented in
`ARCHITECTURE.md`. Do not change a request/response shape without saying so explicitly - the
wrappers and their `src/types/` definitions are the contract.

## UI rules

- Workflow screens before marketing pages. Supervisor views dense and scan-friendly.
- Every screen renders loading, empty, error, and success states.
- **Uncertainty is displayed, never hidden.** The flagged citation sits beside its evidence.
- Review surfaces show flagged item, source metadata, explanation, rubric score, confidence,
  and decision controls together.
- Analytics stay secondary to the review workflow during MVP.

## Known inconsistencies

- `index.css` is a large Bootstrap/Material-style sheet, not Tailwind utilities. It is a
  known gap, not a pattern to copy.
- The Docker build context is the repository root because `src/main.tsx` imports
  `../../bootstrap/assets/css/material-dashboard.css`. Narrowing it breaks the build.
- No frontend test framework yet.

## Commands

```bash
npm install
npm run dev
npm run build
npm run lint
```
