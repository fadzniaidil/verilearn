# 2026-10-08 — Vault topic/domain tags inferred; Vaswani staged year fixed

## Changed files
- `backend/storage/second-brain-staging/a2b0e90f-….json` (local, git-ignored): added
  `"year": 2017` to the one manifest staged before manifests carried a year. PDF and sha256
  unchanged.
- second-brain repo `paper_process/vault_manager.py`: `build_paper_note` no longer hard-codes
  `topic/malware-detection`; `infer_topic_tags` ranks `TOPIC_RULES` by phrase frequency (max 3,
  fallback `topic/unclassified`). `infer_domain_tags` adds `domain/cybersecurity` only when
  security terms appear. Only newly created notes are affected; `ingest` and `ingest-all`
  never rewrite existing notes.
- second-brain repo `tests/test_vault_manager_import_staged.py`: 3 topic tests.

## Verification
- Vault tests: 26 pass.
- Import on a fresh scratchpad copy of the vault: Vaswani note gets `year: 2017` and topics
  transformers / nlp / deep-learning, domain cs + artificial-intelligence; validator 0 errors.
- Leading inferred topic across the 132 existing source papers: malware-detection for 110,
  so the malware corpus keeps its main tag if re-ingested.

## Notes
- The real vault has still not been imported into; the user runs `import-staged` themselves.
