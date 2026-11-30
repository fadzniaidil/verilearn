<div align="center">

# 🛡️ VERILEARN — AI Learning Cycle

**Human-in-the-loop verification for AI-assisted academic writing**

Detect hallucinated references, weak evidence and student inattention in FYP thesis drafts,
then route every uncertain case to a supervisor instead of letting AI make the final call.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-raw%20SQL-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-Vite%20%2B%20Tailwind-61DAFB?logo=react&logoColor=black)
![HITL](https://img.shields.io/badge/Decisions-human%20in%20the%20loop-orange)

![VERILEARN sign-in](docs/screenshots/01-login.png)

</div>

---

> 🎬 **[Watch the demo video](#demo-video)**: a 3-minute student → AI → supervisor walkthrough.

## Why VERILEARN?

Students increasingly draft theses with AI help. That brings two risks: **fabricated or
misattributed references** (AI hallucination) and **claims the student never checked**
(inattention). VERILEARN checks citations against real academic records, scores each
reference on a rubric, and sends anything risky, low-confidence or conflicting to a human
supervisor. The AI explains; people decide.

## The AI Learning Cycle

![VERILEARN AI Learning Cycle](docs/verilearn-ai-learning-cycle.jpeg)

| # | Stage | What happens |
| - | ----- | ------------ |
| 1 | **Student Submission** | Upload a draft, attach references, complete the AI-use checklist. |
| 2 | **AI Verification** | Extract citations, check citation patterns, flag evidence risks. |
| 3 | **Reference Crawler** | Confirm each source exists via Crossref / DOI and other databases. |
| 4 | **Risk Routing** | High → supervisor (priority), medium → guided review, low + confident → auto-approve. |
| 5 | **Supervisor Review** | Approve, reject or request revision, with comments and an audit trail. |
| 6 | **Reflection & Revision** | Student reads the feedback and resubmits as a **new version** — nothing is overwritten. |

## Screenshots

**Supervisor review queue**: cases routed for human judgement, sorted by risk, with score, confidence and routing reason.

![Supervisor review queue](docs/screenshots/03-supervisor-review-queue.png)

**Case review**: rubric score, risk, confidence and priority, plus per-reference verification evidence.

![Case review](docs/screenshots/04-case-review.png)

**Expert decision**: the supervisor approves, asks for a revision or rejects, with required comments and an audit trail.

![Expert decision](docs/screenshots/05-expert-decision.png)

**Student workspace**: submissions, revision status and supervisor feedback in one place.

![Student workspace](docs/screenshots/02-student-workspace.png)

## Architecture

![VERILEARN architecture layers](docs/verilearn-architecture-layers.jpeg)

Seven layers: **Input → AI Detection & Analysis → Rubric Scoring → Decision Routing →
HITL Review → Data & Audit Storage → Feedback & Learning**. See
[ARCHITECTURE.md](ARCHITECTURE.md) for the as-built map of routes, tables and services.

### Rubric and routing

Each reference is scored 0–20 (Existence, Credibility, Relevance, Accuracy, 0–5 each):

| Score | Risk | Route |
| ----- | ---- | ----- |
| 0–8 | 🔴 High | Supervisor review queue, prioritised |
| 9–14 | 🟠 Medium | Supervisor review queue |
| 15–20 | 🟢 Low | Auto-approve **only** with high confidence, otherwise review |

Any conflict between verification, model and rubric signals goes to a supervisor.

## Features

- **Versioned submissions** — every upload is a new `ThesisVersion`; analysis stays traceable.
- **Citation & bibliography extraction** from PDF / DOCX / Markdown (optional Docling conversion).
- **Reference verification** via Crossref / DOI, with a lookup cache for auditability.
- **Claim analysis** — deterministic extraction plus an optional structured LLM assessment.
- **Role workspaces** — Student, Supervisor, Examiner, Coordinator and Admin.
- **Supervisor review queue** with decisions, comments and overrides, all audited.
- **AI paper crawler & Second Brain** — shortlist open-access papers and stage approved PDFs
  for an external Obsidian research vault.
- **No API keys stored** — AI runs through a locally signed-in Claude Code CLI or Codex CLI.

## Tech stack

| Layer | Technology |
| ----- | ---------- |
| Frontend | React, Vite, Tailwind CSS (Node.js 26 target) |
| Backend | FastAPI, Python 3.12 |
| Database | PostgreSQL with raw, parameterised SQL (no ORM) |
| AI | Claude Code CLI (`claude_cli`, default) or Codex CLI (`codex_cli`) |

## Getting started

**Prerequisites:** Python 3.12 + [uv](https://docs.astral.sh/uv/), Node.js, PostgreSQL, and
(for AI steps) a signed-in Claude Code or Codex CLI on the same machine.

```bash
cp .env.example .env   # set DATABASE_URL and other values
```

Backend:

```bash
cd backend
uv sync
uv run python -m app.db.migrate
uv run uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. API docs live at <http://localhost:8000/api/docs>, health check at
`GET /api/health`. Default database: `postgresql://root@localhost:5432/verilearn`.

### Tests

```bash
cd backend && uv run pytest
```

```bash
cd frontend && npm run lint && npm run build
```

## Demo video

A 3-minute walkthrough from the student's upload, through AI verification, to the
supervisor's decision. Click the image to watch.

[![Watch the VERILEARN walkthrough](docs/screenshots/00-demo-thumbnail.png)](docs/demo/verilearn-walkthrough.mp4)

▶️ [docs/demo/verilearn-walkthrough.mp4](docs/demo/verilearn-walkthrough.mp4)

## Repository layout

```
backend/    FastAPI app — api/routes, services, schemas, db/migrations
frontend/   React app — pages, components, api, hooks, types
docs/       Plans, diagrams, demo and review notes
```

## Documentation

| File | Answers |
| ---- | ------- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | What exists today, and where |
| [docs/project-plan.md](docs/project-plan.md) | What we intend to build, and why |
| [docs/development-plan.md](docs/development-plan.md) | Milestones and quality bars |
| [docs/database-plan.md](docs/database-plan.md) | Schema and migration rules |
| [AGENTS.md](AGENTS.md) | Rules that govern all work |

## Principles

- AI never has final academic authority — flagged cases always reach a person.
- Prior analysis records are never deleted or overwritten.
- Full thesis content is not sent to third-party services unless explicitly designed for it.
