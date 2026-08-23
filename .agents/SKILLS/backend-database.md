# Backend Database Skill Notes

## Skills

- `supabase-postgres-best-practices`
- `neon-postgres`

## Source Repos

- `supabase/agent-skills`
- `neondatabase/agent-skills`

## Use For

- Postgres schema design.
- Indexing strategy.
- Query performance.
- Raw SQL query design.
- Row-level security planning if Supabase is selected.
- Database branching and migration workflow if Neon is selected.
- Migration safety and audit-friendly persistence.

## VERILEARN Data Guidance

Core entities to support:

- User
- Student
- Supervisor
- Submission
- ThesisVersion
- ParsedDocument
- Citation
- Reference
- ReferenceVerification
- Claim
- ClaimEvidenceResult
- RubricScore
- RiskAssessment
- ReviewQueueItem
- ExpertDecision
- StudentFeedback
- AuditEvent

## Persistence Rules

- Use raw SQL; do not use SQLAlchemy or another ORM by default.
- Use parameterized queries only.
- Keep SQL query modules or `.sql` files readable and versioned.
- Preserve thesis version history.
- Store analysis results against the exact thesis version.
- Store crawler responses or normalized metadata for auditability.
- Cache external reference verification results where possible.
- Store expert decisions with comments, timestamps, decision type, and overrides.
- Keep audit events for uploads, analysis, routing, expert decisions, and feedback generation.

## Open Database Decisions

- Whether to use plain Postgres, Supabase, Neon, SQLite for MVP, or another store.
- Whether authentication and row-level security are required in the first MVP.
- How long to retain uploaded thesis files and external crawler cache entries.
