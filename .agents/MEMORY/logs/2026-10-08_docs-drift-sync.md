# 2026-10-08 — Sync docs with the code as built

## Changed files
- `ARCHITECTURE.md`: AI provider table now lists `claude_cli` and `codex_cli` (the removed HTTP
  providers were still listed); documented `ai_response_cache` and `council_deliberations`
  (migration 037) and the council escalation path; documented auto-verification on upload
  (`services/auto_verification.py`, `thesis_versions.verification_state`); table count 25 → 28,
  adding `reference_crawl_recommendations`, `ai_response_cache`, `council_deliberations`;
  Known Gaps corrected for the unconfigured-AI behaviour (now reported as a failed stage, not
  skipped silently) and for routing thresholds (configurable, confidence threshold recorded).
- `CLAUDE.md`, `MEMORY.md`, `docs/development-plan.md`: AI verification described as local CLI
  providers (Claude Code default, Codex kept by user decision) instead of "one provider".
- `docs/review/02-findings.md`: status header updated; Finding 8 marked resolved by background
  verification on upload.
- `docs/improvement/01-remediation-plan.md`: Findings 8/9, documentation drift and the route
  authorization test marked done.
- `docs/development-plan.md`: "Open Development Decisions" split into resolved and still open.

## Verification
- Table count checked against the local `verilearn` database (28 plus `schema_migrations`).
- Provider constraint checked in migration 036; threshold settings in `core/config.py`;
  `risk_assessments.high_confidence_threshold` column confirmed in the database.
- `app/tests/test_auto_verification.py` passes (3 tests). No code changed.

## Notes
- `AGENTS.md` has no provider wording, so it was not changed.
- The manual `POST /verify` route is still synchronous; only upload runs in the background.
