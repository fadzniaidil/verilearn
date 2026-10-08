# Flow Verification Review — 2026-09-17

A live, end-to-end verification of the VERILEARN AI Learning Cycle against the
running stack (backend on `:8000`, frontend on `:5173`, local PostgreSQL
`verilearn`). Nothing here is inferred from the plan documents: every claim is
backed by a request that was made, a row that was written, or a screen that was
read.

| Document | Contents |
| --- | --- |
| [`01-flow-verification.md`](01-flow-verification.md) | Stage-by-stage trace of the six-stage cycle, with the evidence for each. |
| [`02-findings.md`](02-findings.md) | Ranked defects and gaps, each with a reproduction. |
| [`03-method.md`](03-method.md) | How the run was performed, so it can be repeated. |

## Verdict

**The cycle is real and it works.** A draft was uploaded, parsed, its references
verified against Crossref, its unconfirmed references assessed for fabrication,
its claims analysed, scored 7/20, routed to a supervisor as high risk, decided
on with a mandatory comment, turned into student feedback, and resubmitted as a
new version — with every prior analysis preserved. The backend suite passes
(148 tests).

The central product claim also holds under test. Given five references — two
real, one fabricated, two unindexed-but-plausible — the system did not treat
"Crossref cannot confirm it" as "it does not exist". It separated them:

| Reference | Crossref | AI fabrication check | Correct? |
| --- | --- | --- | --- |
| Vaswani et al. (2017), *Attention is all you need* | `not_found` | `likely_genuine` | ✅ real |
| Devlin et al. (2019), *BERT* | `verified` | not run (confirmed) | ✅ real |
| Karpova & Lindgren (2021) — **invented for this test** | `not_found` | `likely_fabricated` | ✅ fabricated |
| Mwangi (2023) — invented, no DOI | `uncertain` | `indeterminate` | ✅ conservative |
| Okafor et al. (2022) — invented, fake DOI prefix | `not_found` | `indeterminate` | ✅ conservative |

That is the behaviour the framework exists to produce, and it produced it.

## What is not safe to ship

Three things stand between this and a deployment, none of them in the analysis
logic itself:

1. **Almost nothing is authorized.** One route of roughly thirty-four validates
   the session. An unauthenticated caller who knows a submission id can read a
   student's analysis, the review queue, and their feedback — and can create
   submissions and trigger scoring. (Finding 1)
2. **Three of the four accepted upload formats cannot be analysed.** Upload
   accepts `.docx`, `.pdf`, `.txt`, `.md`; the parser accepts `.docx` only. A
   Markdown upload produces a failed parse and the entire chain silently
   no-ops. The UI advertises all four. (Finding 2)
3. **`POST /score` duplicates review work.** Each call writes a new rubric
   score, risk assessment, and a new *pending* queue item. One submission
   accumulated four queue items, one of which had already been decided.
   (Finding 3)

Full list, with severities and reproductions, in
[`02-findings.md`](02-findings.md).
