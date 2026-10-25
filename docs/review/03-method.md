# Method

How the 2026-09-17 flow verification was run, so it can be repeated.

## Environment

```
backend    uv run uvicorn app.main:app --reload    :8000
frontend   npm run dev                             :5173
database   postgresql://root@localhost:5432/verilearn   (migrations applied)
AI         claude_cli provider, signed in on the host
```

Seed state: `demo-student-user`, `demo-supervisor-user`, one active assignment,
zero submissions. Demo credentials are in `frontend/src/constants/roles.ts`
(`student` / `Student@123`, `supervisor` / `Supervisor@123`).

## The test draft

A ~30 line thesis was written for the run, containing five references chosen so
the fabrication check has a verifiable answer:

| # | Reference | Truth |
| --- | --- | --- |
| 1 | Vaswani et al. (2017), *Attention is all you need*, arXiv DOI | **real**, but Crossref does not resolve the arXiv DOI |
| 2 | Devlin et al. (2019), *BERT*, ACL DOI | **real**, Crossref-indexed |
| 3 | Karpova & Lindgren (2021), *Spectral hallucination indices…* | **invented**, plausible venue, invented IEEE-style DOI |
| 4 | Mwangi (2023), *Reference integrity…* | **invented**, no DOI |
| 5 | Okafor et al. (2022), *Supervisor workload…* | **invented**, `10.1000/` placeholder DOI |

References 1 and 3 are the discriminating pair: both are unresolvable in
Crossref, and only one is fake. A system that treats "not in Crossref" as
"fabricated" fails on reference 1; one that never flags anything fails on
reference 3.

The body text also carries five in-text citations and several quantitative
claims ("42% of AI-generated citations…", "fell from 45 minutes to 18
minutes") so claim extraction has material to work on.

The draft was uploaded twice — once as `.md` (to exercise the non-DOCX path)
and once as `.docx` built from the same content with `python-docx`.

## Sequence

1. `POST /api/auth/login` — student; also checked that a wrong password is
   rejected.
2. `POST /api/submissions` — create.
3. `POST /api/submissions/{id}/versions` — upload `.md` → v1.
4. `POST /api/submissions/{id}/verify` — observe the unsupported-format path.
5. `POST /api/submissions/{id}/versions` — upload `.docx` → v2.
6. `POST /api/submissions/{id}/verify` — the full stage-02 run (~31s).
7. `GET /api/submissions/{id}/analysis` — read stored per-reference evidence.
8. `GET /api/review-queue` as supervisor.
9. `POST /api/review-queue/{id}/decision` — first without comments (expect
   422), then with.
10. `GET /api/students/{id}/feedback` — stage 6 output.
11. `POST /api/submissions/{id}/versions` ×2 — resubmission as v3, v4.
12. Direct SQL against `verilearn` to confirm rows, counts, audit events and
    timestamp behaviour.
13. Unauthenticated probes of the main read and write routes.
14. Signed in through the browser at `:5173` and read the rendered student
    workspace, including the network log.

## Caveat on state

The probes in step 13 are writes as well as reads, and they mutated the test
submission — `POST /score` added risk assessments and queue items mid-run. That
is how Finding 3 was discovered, but it means the run is not a clean sequence:
the extra `risk_routed` events and queue items in the database come from the
probes, not from the cycle itself. Timings and counts in
[`01-flow-verification.md`](01-flow-verification.md) are stated with that in
mind.

The test submission and its four versions are still in the local `verilearn`
database. Clear them before using the database for anything else.

## What was not verified

Stated so the review is not read as broader than it is:

- Only the student and supervisor roles were exercised. Admin, examiner and
  coordinator screens and routes were not.
- The crawler routes (`/api/v1/crawl/*`), the Second Brain vault endpoints, and
  the knowledge-graph payload were not exercised beyond confirming that the
  knowledge-graph route rejects an unauthenticated caller.
- Only one draft was tested. Parsing was not stressed with real thesis
  formatting, large bibliographies, or non-APA citation styles.
- No concurrency testing: the per-submission advisory lock on version
  allocation was not tested under parallel upload.
- PDF conversion was not tested; Docling is not installed in this environment.
