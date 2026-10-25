# 2026-09-19 — Provider state: three values, not a boolean

Found by tracing `RuntimeAIConfig` through the knowledge graph. Suite: **250
passed** (was 246). Frontend build and lint clean.

## What was wrong

`CheckCoverage.ai_provider_ready` was a single boolean, so the review banner said
"AI verification is not configured on this host" whether the check had been
switched **off deliberately** by an administrator or switched **on** against a
host where the Claude CLI is missing. Those are different problems with different
owners, and only one of them is a fault anyone needs to go and fix.

`claims/analysis.py:170` already drew the distinction internally
(`if ai_config.enabled and not ai_config.is_ready`), but it could never fire:
`is_ready` returns `enabled` verbatim, so the two states were indistinguishable
by construction.

## The change

`ai_cli.cli_binary_available()` — a new, cheap probe. It resolves
`settings.claude_cli_path` against PATH, or checks it directly when the setting
carries a separator. **Not** a live call: this runs on every review page load and
`test_ai_connection` already exists for the expensive answer. A `False` is
conclusive; a `True` is not a guarantee the CLI is signed in, so a failed
assessment is still recorded as a check that did not run.

`CheckCoverage.ai_provider_ready` → `ai_provider_state`, one of:

| State | Meaning |
| --- | --- |
| `ready` | enabled, and the binary resolves on this host |
| `disabled` | switched off in admin settings; nothing is broken |
| `unavailable` | switched on, binary missing: a deployment fault |

Replaced rather than added alongside — two fields that can disagree is the shape
of bug this whole review sequence has been about. The banner now carries three
sentences, and the `unavailable` one says plainly that it is a deployment problem
rather than a setting.

## Why the count stays separate

`fabrication_check_missing_count` is counted from the verification rows, not
derived from `ai_provider_state`. It is **historical**: turning the provider back
on must not silently clear the warning from every draft analysed while it was off.
There is a test for exactly that.

## Verification

- `uv run pytest` → 250 passed (4 new: one per state, plus the historical-count
  guard). `npm run build`, `npm run lint` clean.
- Live: `GET /api/review-queue/{id}` returns
  `ai_provider_state: ready`, `vault_attached: false`,
  `fabrication_check_missing_count: 0` on this host.

## Note

The knowledge graph built the same day is what surfaced this: the trace showed
`RuntimeAIConfig` bridging four communities with five gates but only two places
that report the gate, and `analysis.py` drawing a distinction the coverage
service flattened. Graph outputs live in `graphify-out/` and are gitignored.
