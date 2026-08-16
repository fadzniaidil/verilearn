import re
from pathlib import Path

from psycopg import Connection

from app.core.config import settings

_WORD = re.compile(r"[a-z][a-z0-9'-]+", re.I)
_STOP = {"the", "and", "for", "that", "with", "from", "this", "were", "was", "are", "into", "than", "their"}
MAX_PAPERS = 100
MAX_EXCERPTS = 3
MAX_EXCERPT_CHARS = 1200


def retrieve_ingested_evidence(connection: Connection, claim_text: str, reference_id: str | None) -> list[dict]:
    rows = connection.execute(
        """
        SELECT rlp.id AS paper_id, rlp.title, rlp.normalized_doi, rlp.review_status,
               latest.id AS content_version_id, latest.markdown_path,
               (rlrl.reference_id IS NOT NULL) AS exact_reference_match
        FROM research_library_papers rlp
        JOIN LATERAL (
          SELECT id, markdown_path FROM research_library_content_versions
          WHERE research_library_paper_id = rlp.id AND extraction_status = 'completed'
            AND markdown_path IS NOT NULL ORDER BY version_number DESC LIMIT 1
        ) latest ON TRUE
        LEFT JOIN research_library_reference_links rlrl
          ON rlrl.research_library_paper_id = rlp.id AND rlrl.reference_id = %s
        WHERE rlp.review_status <> 'rejected'
        ORDER BY (rlrl.reference_id IS NOT NULL) DESC, rlp.updated_at DESC
        LIMIT %s
        """,
        (reference_id, MAX_PAPERS),
    ).fetchall()
    claim_terms = _terms(claim_text)
    candidates: list[tuple[float, dict]] = []
    for row in rows:
        text = _read_safe_markdown(row["markdown_path"])
        if not text:
            continue
        for paragraph_index, paragraph in enumerate(_paragraphs(text)):
            overlap = len(claim_terms & _terms(paragraph)) / max(1, len(claim_terms))
            if overlap <= 0:
                continue
            score = overlap + (0.5 if row["exact_reference_match"] else 0.0)
            candidates.append((score, {
                "evidence_id": f"{row['content_version_id']}:{paragraph_index}",
                "paper_id": row["paper_id"], "paper_title": row["title"],
                "doi": row["normalized_doi"], "review_status": row["review_status"],
                "exact_reference_match": row["exact_reference_match"],
                "retrieval_score": round(min(score, 1.0), 3),
                "excerpt": paragraph[:MAX_EXCERPT_CHARS],
            }))
    candidates.sort(key=lambda item: (-item[0], item[1]["evidence_id"]))
    return [item for _, item in candidates[:MAX_EXCERPTS]]


def _read_safe_markdown(value: str) -> str | None:
    try:
        path = Path(value).resolve(strict=True)
        root = settings.second_brain_storage_dir.resolve()
        if not path.is_relative_to(root) or path.is_symlink() or path.stat().st_size > 20 * 1024 * 1024:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return None


def _paragraphs(text: str) -> list[str]:
    return [re.sub(r"\s+", " ", part).strip() for part in re.split(r"\n\s*\n", text) if len(part.strip()) >= 40]


def _terms(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(text) if len(word) > 3 and word.lower() not in _STOP}
