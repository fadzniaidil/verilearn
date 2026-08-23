# 2026-08-24 - Agent documentation folders and log relocation

## Changed files

- Added `.agents/ARCHITECTURE/{README,backend-architecture,frontend-architecture}.md`
- Added `.agents/DESIGN/{README,design-principles,ui-patterns,visual-language}.md`
- Added `.agents/WORKFLOWS/{README,development-workflow,backend-change-workflow,frontend-change-workflow,review-and-release-workflow}.md`
- Added `.agents/MEMORY/{README,CHANGELOG,decisions,open-questions}.md`
- Moved `.logs/` to `.agents/MEMORY/logs/` (88 files, `git mv`, contents unchanged)
- Updated log-path references in `AGENTS.md`, `CLAUDE.md`, `MEMORY.md`, `.dockerignore`,
  and the new `.agents` docs

## What changed

`.agents` previously held only SOULS and SKILLS. Architecture, design direction, working
procedure, and change history now have agent-facing homes. The new files are briefs over the
canonical root documents (`ARCHITECTURE.md`, `AGENTS.md`, `docs/`), not replacements - each
README says so explicitly.

The change log directory moved under `.agents/MEMORY/logs/` so all project memory sits in one
place. Files were moved with `git mv`; no log content was edited, preserving the insert-only
convention.

## Verification

- `.agents/MEMORY/logs/` contains 88 files, matching the previous `.logs/` count.
- No remaining `.logs` references outside git history.
- Documentation-only change; no backend or frontend code touched, so no test run applies.

## Notes and risks

- Any external tooling, script, or bookmark pointing at `.logs/` needs updating.
- `.dockerignore` now ignores `.agents/MEMORY/logs/`; the rest of `.agents` is still copied
  into build contexts as before.
