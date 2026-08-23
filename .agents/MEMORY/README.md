# .agents/MEMORY

Tracks how the project changes over time, for agents starting a session with no prior context.

| File | Holds |
| --- | --- |
| `CHANGELOG.md` | Reverse-chronological record of meaningful project changes. |
| `decisions.md` | Durable decisions and their reasons. Append-only. |
| `open-questions.md` | Known unknowns, deferred work, and active risks. |
| `logs/` | Dated, insert-only per-change logs (formerly the repository-root `.logs/`). |

## Relationship to the other memory surfaces

| Surface | Role |
| --- | --- |
| `.agents/MEMORY/logs/<YYYY-MM-DD>_<changes>.md` | Insert-only per-change detail: files touched, verification, risks. Never edited. |
| `.agents/MEMORY/CHANGELOG.md` | Condensed index over those logs - one line per change, pointing at the log file. |
| `.agents/MEMORY/decisions.md` | *Why* something is the way it is, when the reason is not visible in the code. |
| `MEMORY.md` (root) | Stable project-level decisions surfaced to every session. |
| `ARCHITECTURE.md` | What exists today. Not a history. |

## How to update

After any project change:

1. Write the `.agents/MEMORY/logs/` entry first - it is the primary record.
2. Add one `CHANGELOG.md` line referencing that log file.
3. If the change locks in a decision future work must respect, append it to `decisions.md`
   with the date and the reason.
4. If it opened or closed an unknown, update `open-questions.md`.

Rules: entries are dated with absolute dates. Do not rewrite history - correct an earlier
entry by appending a new one that supersedes it. Do not duplicate here what the code, git
history, or `ARCHITECTURE.md` already records.
