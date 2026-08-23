# Claim analysis live submission test

## Summary

Created and processed a real DOCX submission through the running Docker stack to exercise upload, parsing, Crossref verification, claim-evidence analysis, scoring, and HITL routing.

- Submission: `3f8d45f6-38dc-4929-af20-db112c3b0dae`
- Thesis version: `fc4583a6-e2c6-488b-89f1-037d7baef00c`
- Latest claim analysis: `6d55cf24-3d52-428c-9045-889e7ae4091d`
- Review queue item: `efce2856-c12d-4265-917f-ba3f91a26a53`
- Result: 3 claims, 1 supported, 2 requiring review, with a deliberately contradictory pair detected.
- Score: 17/20, low risk with 0.91 confidence, routed to human review because claim-level uncertainty/conflict overrides auto-approval.

## Changes

- Corrected negation detection so the phrase `without human review` does not make both positive and explicitly negated claims appear equivalent.
- Corrected bibliography-title extraction when the title follows a parenthesized publication year.
- Strengthened the claim-analysis regression test with the live-test wording.

## Verification

- Live Crossref DOI verification succeeded for `10.1038/nature14539` at confidence 0.88.
- Reran claim analysis and confirmed both contradictory claims are marked `possible_conflict`.
- Backend test suite: 86 passed, 1 skipped.

## Notes

- Optional Docling Markdown conversion is not installed in the backend image. The built-in DOCX parser completed successfully, so this did not block the workflow.
