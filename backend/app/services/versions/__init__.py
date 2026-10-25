from app.services.versions.comparison import compare_submission_versions
from app.services.versions.matching import match_references, normalize_doi, normalize_title

__all__ = [
    "compare_submission_versions",
    "match_references",
    "normalize_doi",
    "normalize_title",
]
