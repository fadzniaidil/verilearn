# 2026-09-25 — Automatic crawl: arXiv, Springer Nature, keyed sources

## Changed files

- `backend/app/services/references/crawler_sources.py` — new
  `SpringerCrawlerService` (Springer Nature Meta API v2, `SPRINGER_API_KEY`;
  PDF offered only for open-access records). arXiv now fetched with `urllib`
  in a worker thread and throttled to one request per 3 s per event loop.
- `backend/app/services/references/submission_crawler.py` — automatic crawl
  queries Crossref, OpenAlex and arXiv always, plus IEEE / Springer / Scopus /
  SerpAPI Scholar when their keys are set (3 results per source). Candidates
  without a landing page link to `https://doi.org/<doi>`.
- `backend/app/api/routes/crawler.py`, `backend/app/schemas/crawler.py` —
  "Springer Nature" platform in the manual crawler.
- `backend/app/core/config.py`, `.env.example` — `SPRINGER_API_KEY`.
- `backend/app/tests/test_crawler_sources.py` — Springer key gate, record
  mapping (open-access PDF only), keyed-source selection.
- `ARCHITECTURE.md` — source table and automatic-crawl description.

## Finding: arXiv was silently broken

Every arXiv search from httpx returned an empty HTTP 406, for both the manual
crawler and the new automatic crawl. Not headers, URL encoding, proxy, SSL
context or User-Agent: identical request bytes over `urllib` / `http.client` /
curl get 200. Earlier "200"s seen during diagnosis were CDN cache hits. The
connector logged a warning and returned `[]`, so it looked like "no results".

## Verification

- Live: "Language Models are Few-Shot Learners" → 9 results from Crossref,
  OpenAlex and arXiv. Workload draft (4 fabricated references) → 9 candidates
  checked each, all `no_candidate_found` (best 0.42–0.60).
- `uv run pytest` 317 passed; `ruff check` clean.

## Notes

- Sci-Hub deliberately not added (copyright infringement); legal full text
  comes via Unpaywall, OpenAlex OA links and arXiv.
- IEEE, Springer, Scopus, SerpAPI remain inactive until keys are supplied.
- Each unresolved reference now costs ≥ 3 s of arXiv throttle in the
  background verification run.
