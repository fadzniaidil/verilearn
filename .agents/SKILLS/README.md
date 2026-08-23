# VERILEARN Project Skills

This directory records skills selected from `https://www.skills.sh/` for the VERILEARN frontend and backend.

Project frontend stack:

- React.js
- Vite
- Tailwind CSS
- Target runtime: Node.js 26 where available

Project backend stack:

- FastAPI
- Python 3.12
- Raw SQL persistence; no SQLAlchemy or ORM by default

## Frontend Skills

| Skill | Source Repo | Local Note |
| --- | --- | --- |
| `vercel-react-best-practices` | `vercel-labs/agent-skills` | React performance, data-fetching, re-renders, bundle size. |
| `vercel-composition-patterns` | `vercel-labs/agent-skills` | Scalable React component APIs and composition. |
| `shadcn` | `shadcn/ui` | shadcn/ui usage, theming, customization, Tailwind integration. |
| `tailwind-design-system` | `wshobson/agents` | Tailwind tokens, variants, reusable component patterns. |
| `frontend-design` | `anthropics/skills` | General frontend design and visual polish guidance. |
| `web-design-guidelines` | `vercel-labs/agent-skills` | Spacing, typography, interaction, accessibility, consistency. |
| `webapp-testing` | `anthropics/skills` | Unit, integration, and end-to-end testing for web apps. |
| `playwright-best-practices` | `currents-dev/playwright-best-practices-skill` | Playwright selectors, fixtures, test isolation, CI patterns. |

## Backend Skills

| Skill | Source Repo | Local Note |
| --- | --- | --- |
| `fastapi-python` | `mindrally/skills` | FastAPI and Python backend conventions, Pydantic models, async operations, route structure. |
| `fastapi-expert` | `jeffallan/claude-skills` | Production FastAPI, async Python, Pydantic v2, auth, API performance. |
| `fastapi-router-py` | `microsoft/agent-skills` | FastAPI router templates with response models, auth patterns, HTTP status codes. |
| `supabase-postgres-best-practices` | `supabase/agent-skills` | General Postgres schema design, indexing, RLS, query performance. Use raw SQL, not ORM patterns. |
| `neon-postgres` | `neondatabase/agent-skills` | Neon Postgres branching, migrations, and serverless connection behavior. |
| `test-driven-development` | `obra/superpowers` | TDD loop for backend services, scoring, routing, and API behavior. |
| `verification-before-completion` | `obra/superpowers` | Final verification pass before backend work is considered done. |

## Optional Skills

| Skill | Source Repo | Use When |
| --- | --- | --- |
| `typescript-advanced-types` | `wshobson/agents` | Use when frontend TypeScript types become complex. |
| `extract-design-system` | `arvindrk/extract-design-system` | Use after the UI has enough patterns to extract a design system. |
| `critique` | `pbakaus/impeccable` | Use for structured UI review passes. |
| `polish` | `pbakaus/impeccable` | Use for final visual refinement. |
| `delight` | `pbakaus/impeccable` | Use for subtle motion and micro-interactions. |
| `quieter` | `pbakaus/impeccable` | Use to make review dashboards calmer and less visually noisy. |
| `backend-testing` | `supercent-io/skills-template` | Use for backend test patterns, including FastAPI and Pytest examples. |
| `python-backend-expert` | `hieutrtr/ai1-skills` | Use only for non-ORM FastAPI, Pydantic, service, and repository guidance. Ignore ORM and migration-tool guidance. |
| `python-backend` | `anton-abyzov/specweave` | Use for general Python API and data-processing backend work. |
| `fastapi` | `itechmeat/llm-code` | Use for basic FastAPI REST API creation. |
| `fastapi-microservices-development` | `manutej/luxor-claude-marketplace` | Use only if the backend evolves into multiple services. |
| `systematic-debugging` | `obra/superpowers` | Use to debug API, parser, crawler, scoring, and database issues methodically. |
| `writing-plans` | `obra/superpowers` | Use for larger backend milestones before implementation. |
| `executing-plans` | `obra/superpowers` | Use for step-by-step implementation with checkpoints. |

## Suggested Install Commands

These are notes only. Run them only when the project is ready to install external skills:

```bash
npx skills add vercel-labs/agent-skills
npx skills add anthropics/skills
npx skills add shadcn/ui
npx skills add currents-dev/playwright-best-practices-skill
npx skills add https://github.com/mindrally/skills --skill fastapi-python
npx skills add https://github.com/microsoft/agent-skills --skill fastapi-router-py
npx skills add supabase/agent-skills
npx skills add obra/superpowers
```

## Source Pages

- React skills: `https://www.skills.sh/topic/react`
- Design and UI skills: `https://www.skills.sh/topic/design`
- Testing skills: `https://www.skills.sh/topic/testing`
- Database skills: `https://www.skills.sh/topic/databases`
- Agent workflow skills: `https://www.skills.sh/topic/agent-workflows`
- FastAPI Python: `https://skills.sh/mindrally/skills/fastapi-python`
- Python Backend Expert: `https://skills.sh/hieutrtr/ai1-skills/python-backend-expert`
- FastAPI Router: `https://skills.sh/microsoft/agent-skills/fastapi-router-py`
