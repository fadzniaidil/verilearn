# Reconcile legacy research-library columns

Added migration 024 to remove obsolete non-null requirements on the early
`research_library_papers.crawler_paper_id` and `source_db` columns. Current ingestion records
source provenance in `research_library_sources`; the legacy constraints caused valid admin
ingestion to fail. Verified by retrying a legally available open-access MDPI paper through
the crawler and admin ingestion workflow.
