# 2026-09-22 — Keep system boilerplate and headings out of the claim set

## Why

Running AI verification on a Markdown upload surfaced three "claims" the student
never wrote:

- `Converted from md for VERILEARN review.`
- `This Markdown artifact is a readable review copy; the original upload remains the audit source.`
- `Supervisor Workload Modelling in Postgraduate Programmes` (the document's own H1)

The first two are the converter's provenance banner — text the system wrote about itself.
The third is a heading. All three were counted in `claims_total` and `claims_requiring_review`
(9 of 9 on that draft), which feeds the relevance score and puts non-claims in front of a
supervisor for academic judgement.

Markdown markers are stripped before the claim extractor runs, so by then a banner and a
heading look like ordinary prose. The fix had to happen where the structure is still known.

## Changed files

- `services/parsing/markdown_converter.py` — `CONVERSION_BANNER_MARKER` and
  `is_conversion_banner()`. The converter writes the banner, so the parser recognising it is
  the system knowing its own output, not a heuristic. Matched on the blockquote marker plus
  a fixed phrase rather than the whole sentence, so rewording around it does not silently
  stop the filter working.
- `services/parsing/docx_parser.py` — `parse_markdown` drops banner blocks before
  `_strip_markdown` flattens them. Done at parse time, so every downstream consumer benefits
  (citations, claims, AI, rubric), not just the claim extractor.
- `services/claims/analysis.py` — `_extract_claims` skips sentences with no terminal
  punctuation. That is the only signal a heading has left by then. Deliberately conservative:
  a sentence carrying a citation is kept whatever it ends with, because a full stop lost in
  conversion must not drop a real claim.

## Verification

- Re-ran the real draft through upload → analyze → analyze-claims: **9 claims → 6**, and all
  six are genuine body prose. The three removed were exactly the two banner sentences and the
  H1.
- `test_claim_analysis.py`: `test_headings_are_not_scored_as_claims`,
  `test_a_cited_sentence_survives_a_missing_full_stop` (the guard against over-filtering).
- `test_submissions.py`: `test_conversion_banner_is_not_parsed_as_the_student_text` — end to
  end through the real upload path.

## Notes and remaining risks

- The terminal-punctuation rule is a heuristic for headings. A body sentence that both lacks
  a full stop *and* carries no citation is dropped. Judged the right trade: that shape is
  rare in prose, and the alternative was scoring every heading in every document.
- Only the Markdown path carried the banner into claims, but the heading fix applies to all
  formats, since DOCX headings arrive as ordinary paragraphs too.
- Documents parsed before this change keep their old claim rows. Nothing backfills, and
  nothing should: analysis records are per version and are never rewritten.
