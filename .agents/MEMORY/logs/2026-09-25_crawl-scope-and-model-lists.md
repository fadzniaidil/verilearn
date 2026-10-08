# 2026-09-25 — Crawl scoped to latest parse; model lists refreshed

## Changed files

- `backend/app/services/references/submission_crawler.py` — unmatched-reference
  crawl now reads only the latest parsed document of the current version, not
  every parse of it.
- `backend/app/services/review/queue.py` — review-panel crawl recommendations
  are scoped to the review item's `parsed_document_id` and ordered by
  bibliography index.
- `frontend/src/components/admin/AISettingsPanel.tsx` — Claude list now
  claude-fable-5-1 / claude-opus-5-5 / claude-sonnet-5 / claude-haiku-4-5
  (dropped claude-opus-5); Codex labels realigned with
  `~/.codex/models_cache.json` (gpt-6-* current, gpt-5.6-* older, gpt-5.5 legacy).
- `backend/app/tests/test_codex_cli_provider.py` — availability test pins
  `codex_cli_path` to a bare name so a local `.env` absolute path cannot break it.

## Why

Re-analysis appends a new parse of the same version (never overwrites). The
crawler and panel read at version/submission scope, so the workload draft,
analysed 6 times, showed 24 crawl rows for 4 references and re-crawled stale
copies each run.

## Verification

- Live: re-ran crawl on submission b6e885b6… → 4 references crawled, review
  panel returns 4 rows (was 24).
- Live positive control: "Attention is all you need" and "Deep residual
  learning…" matched at 1.0 via OpenAlex/Crossref; fabricated workload
  references stay `no_candidate_found` (best 0.42–0.60 < 0.72 threshold).
- `uv run pytest` — 313 passed before the test fix, the 1 failure (env-dependent
  Codex availability test) now passes. `npm run lint` clean.

## Risks / notes

- Installed Claude Code CLI is 2.1.231: claude-fable-5-1 needs ≥ 2.1.251 and
  claude-opus-5-5 needs ≥ 2.1.280. Selecting either fails at Test connection
  until the CLI is upgraded (`brew upgrade --cask claude-code`).
- Stale crawl rows for older parses remain in `reference_crawl_recommendations`
  (append-only audit); they are no longer displayed.
- No regression test yet for multi-parse crawl scoping.
