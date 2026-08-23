# Decisions

Append-only. Each entry: date, decision, reason. Supersede by appending, never by editing.

---

**Undated (established at project start) - AI never issues final academic judgement.**
Medium-risk, high-risk, low-confidence, and conflicting cases must reach a human. The system
exists to support supervisor review, so any autonomous approval path outside low-risk +
high-confidence would defeat its purpose.

**Undated - Raw parameterized SQL, no ORM.** Schema changes stay explicit and auditable, which
matters because analysis records are evidence. Do not introduce SQLAlchemy or another ORM
unless the user explicitly reverses this.

**Undated - Migrations are immutable once applied.** Add a new file; never edit an applied
one. Applied databases cannot be retroactively corrected otherwise.

**Undated - Versions are never overwritten.** Resubmission creates a new thesis version and
new evaluation records so the revision history stays auditable.

**Undated - No access-bypass sources.** Sci-Hub and equivalents must not be integrated;
Google Scholar only through the licensed SerpAPI path.

**Undated - Thesis text stays internal.** External AI calls carry only extracted claims and
citation metadata, never full thesis content, and full text is never logged.

**2026-08-24 - Agent documentation split into ARCHITECTURE / DESIGN / WORKFLOWS / MEMORY under
`.agents`.** Reason: `.agents` previously held only SOULS and SKILLS, so architecture, design
direction, procedure, and change history had no agent-facing home and were re-derived from
root documents each session. The root `ARCHITECTURE.md`, `AGENTS.md`, and `docs/` remain
canonical; these folders are briefs over them, not replacements.
