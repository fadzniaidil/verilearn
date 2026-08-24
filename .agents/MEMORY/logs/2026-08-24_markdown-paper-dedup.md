# 2026-08-24 - Markdown paper collection de-duplication

## Problem

`/research-papers` listed the same paper twice, e.g. "A Compact Multi-Step Framework
for Packing Identification..." under both `2026/A Compact Multi-Step Framework for
Packing Identification in Portable Executable Files for Malware Static Analysis.md`
and `2026/A_Compact_Multi-Step_Framework_for_Packing_Identif.md`.

## Where the duplication lives

**On disk, not in the database.** There is no table for these papers -
`list_markdown_papers()` walks `backend/second_brain_seed/paper_md` on every request
and derives each record's id from its relative path. Two files therefore always
produced two records.

Of the 132 files, 19 are re-ingests: 13 byte-identical pairs (mostly the same paper
copied into both `REF/` and `META/`, plus `file.md` / `file (1).md`) and 6 pairs that
are the same paper converted twice by different converters, so the bytes differ and
only the title links them. 113 distinct papers remain.

## Changed files

- `backend/app/services/second_brain/markdown_papers.py` - `_summary` became the public
  `scan_markdown_paper`, returning the summary plus a whitespace-normalized content
  hash. New `deduplicate()` groups scans by content hash and by normalized title+year,
  merging groups when one record bridges both keys. `_preference()` picks the surviving
  variant: year collection over `REF`/`META`, non-`(1)` filename, then larger file.
- `backend/app/scripts/dedupe_markdown_papers.py` (new) - one-off disk cleanup, dry-run
  by default, `--apply` moves losers to `storage/second-brain/duplicate-paper-md`.
- `backend/app/tests/test_markdown_papers.py` - the count assertion (`== 132`) was
  replaced by uniqueness assertions, plus unit tests for each grouping rule.
- `ARCHITECTURE.md` - documents the de-duplication and the cleanup script.

No API request/response shapes changed, and `ResearchPapersPage.tsx` was not touched.

## Key decision: titles are only trusted past eight words

Heading extraction frequently lands on a journal banner rather than the paper title -
"Computers & Security", "Contents lists available at ScienceDirect", "Review". A naive
title+year merge collapsed six unrelated ScienceDirect papers into one. Real titles in
this corpus all run past eight words and every observed banner falls short, so short
headings are left to the content hash alone. The first implementation dropped 132 to
104 records with those false merges; the eight-word gate gives the correct 113.

## Verification

- `uv run pytest` - 117 passed.
- `uv run python -m app.scripts.dedupe_markdown_papers` - 132 files, 113 distinct
  papers, 19 duplicates, and every reported pair inspected by hand as a true duplicate.

## Remaining notes

- Title extraction itself is still wrong for banner-headed papers (they display as
  "Computers & Security" in the list). De-duplication now works around it; fixing the
  extraction is separate work and would improve the list UI directly.
- `list_markdown_papers()` reads all 132 files on every request and now hashes them
  too. Fine at this size; it needs a cache if the corpus grows.
- The cleanup script is optional - the API already hides duplicates. It has not been
  run with `--apply`; the files are all still on disk.
