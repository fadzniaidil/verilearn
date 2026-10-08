# 2026-09-19 — Connecting the Second Brain, and a relevance floor

Asked to connect the Second Brain vault and test it. It connected, the test
worked, and the test is what showed the retrieval was returning noise.
Suite: **257 passed** (was 253).

## The vault was here all along

`/Users/bpa/Documents/GitHub/research_project/second-brain` — a **sibling**
checkout, not nested inside this repo, which is exactly what the docs describe.
120 paper notes, all with source text, 63 with DOIs, `human_reviewed: 0`.

## Bug found while connecting: `.env` was never loaded

Pointing `SECOND_BRAIN_VAULT_DIR` at the vault changed nothing, because
`config.py` had **no `env_file` configuration at all**. pydantic-settings read
only real environment variables, so every value in `.env` was silently ignored
and the defaults won — while `.env.example` documents nine settings and
ARCHITECTURE.md said credentials "come from `.env`".

Fixed with `SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")`.
`REPO_ROOT` resolves from the source file, not the cwd: the backend runs as
`uv run --directory backend`, so a relative path would never have found it.
`extra="ignore"` because `.env` carries keys the model does not model.

### Which made the suite non-hermetic

With `.env` loading, a test run inherited the developer's local config, and
`test_claim_analysis_aligns_verified_evidence_and_preserves_runs` immediately
broke: real grounding found evidence for a claim it expected to stay
unsupported. Added `app/tests/conftest.py` with an autouse fixture pinning
`second_brain_vault_dir` to `""`. A suite whose result depends on a machine's
`.env` is not one anyone can trust.

## What the test exposed

Grounding worked mechanically — 9/9 claims, 27 excerpts, full provenance. But
the vault is a **malware/cybersecurity** corpus and the test thesis is about
fabricated citations in academic writing. Every excerpt was unrelated:

> claim: "Attention mechanisms underpin most modern language models (Vaswani, 2017)"
> paper: "Payload-Aware Intrusion Detection with CMAE and Large Language Models"

Scores: min 0.167, max 0.5, mean 0.375. `vault.py` had **no relevance floor** —
anything above zero overlap was a candidate and the top three always returned.

The safety design did hold: every excerpt carried `ai-generated / low`, the run
stayed `completed_with_uncertainty`, and nothing was marked supported.

## The floor

`settings.vault_min_relevance`, default **0.6**, documented as a starting value
like the routing threshold — it needs outcome data before anyone can call it
correct.

**Exact DOI matches bypass it** (identity match, not a lexical guess). They do
*not* bypass the need for some overlap: a claim sharing no wording with any
passage of the paper it cites returns nothing, because surfacing an arbitrary
paragraph from the right paper is the same noise problem at smaller scale. That
boundary is pinned by two tests.

Writing those tests found a real gap in my first implementation: a pre-existing
`if overlap <= 0: continue` sat ahead of the exact-match check, so the bypass
could not fire at zero overlap. Rather than bend the code to a hasty assertion I
resolved the design question deliberately and made the tests state it.

## An empty result now means two things, reported separately

`grounding.grounding_available()` distinguishes them; claim analysis flags
`vault_not_attached` vs `no_grounding_evidence_found`. Collapsing both into
silence would let "we could not check" pass as "we checked and found nothing" —
the same failure this project guards against for unrun AI checks.

## Verification

- `uv run pytest` → 257 passed. Live re-run: **27 excerpts → 0**, flag
  `no_grounding_evidence_found`, still `completed_with_uncertainty`.
- The floor does not blind retrieval: an on-domain query
  ("malware detection using deep learning on grayscale images") still returns 3.
- `vault_attached: true` now reaches the review banner, so that warning line is
  gone.

## Notes

- `.env` backed up as `.env.bak.<timestamp>` before editing.
- This vault cannot meaningfully ground this thesis — the domains do not meet.
  It would ground a cybersecurity thesis well. Worth saying plainly rather than
  reading 0 excerpts as a defect.
