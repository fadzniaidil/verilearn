"""The Second Brain provenance ledger: every paper, where it came from, who reviewed it.

Two sources are merged. `second_brain_staging` records every paper that
entered through VERILEARN (AI-crawl approval or manual upload) with its
approver and import outcome. The vault's own paper notes are the truth about
what is actually in the vault. A vault note with no staging row was there
before VERILEARN recorded anything; it is listed as `pre_existing` with review
`not_recorded` rather than being given an invented history.
"""

from pathlib import Path

from psycopg import Connection

from app.schemas.second_brain_ledger import LedgerPaper, LedgerSummary, SecondBrainLedger
from app.services.second_brain.staging import sync_import_results
from app.services.second_brain.vault import load_papers, normalize_doi, vault_root


def build_ledger(connection: Connection) -> SecondBrainLedger:
    sync_import_results(connection)
    rows = connection.execute(
        """
        SELECT sbs.id, sbs.doi, sbs.title, sbs.year, sbs.source_kind, sbs.review_kind,
               sbs.status, sbs.import_result_json, sbs.created_at, sbs.license,
               sbs.source_url, sbs.original_filename, sbs.submission_id,
               sbs.ai_check_status, sbs.ai_check_json,
               s.title AS submission_title, u.name AS reviewer_name
        FROM second_brain_staging sbs
        LEFT JOIN submissions s ON s.id = sbs.submission_id
        LEFT JOIN users u ON u.id = sbs.approved_by_user_id
        ORDER BY sbs.created_at DESC
        """
    ).fetchall()

    root = vault_root()
    papers = load_papers()
    by_doi = {paper.doi: paper for paper in papers if paper.doi}
    by_note = {_relative(root, paper.note_path): paper for paper in papers}
    claimed: set[str] = set()

    items: list[LedgerPaper] = []
    for row in rows:
        result = row["import_result_json"] or {}
        note = by_note.get(result.get("paper_note") or "") or by_doi.get(normalize_doi(row["doi"]) or "")
        if note is not None:
            claimed.add(note.note_id)
        status = row["status"]
        if status == "staged" and result.get("status") == "failed":
            status = "import_failed"
        items.append(
            LedgerPaper(
                key=f"staging:{row['id']}",
                title=row["title"],
                doi=row["doi"],
                year=row["year"] or (note.year if note else None),
                source=row["source_kind"],
                review=row["review_kind"],
                reviewer_name=row["reviewer_name"],
                status=status,
                status_reason=result.get("reason"),
                added_at=row["created_at"],
                imported_at=result.get("processed_at") if row["status"] == "imported" else None,
                license=row["license"],
                source_url=row["source_url"],
                original_filename=row["original_filename"],
                submission_id=row["submission_id"],
                submission_title=row["submission_title"],
                staging_id=row["id"],
                vault_note=note.note_id if note else None,
                vault_review_status=note.review_status if note else None,
                ai_check_status=row["ai_check_status"],
                ai_check=row["ai_check_json"],
            )
        )

    for paper in papers:
        if paper.note_id in claimed:
            continue
        items.append(
            LedgerPaper(
                key=f"vault:{paper.note_id}",
                title=paper.title,
                doi=paper.doi,
                year=paper.year,
                source="pre_existing",
                review="not_recorded",
                status="in_vault",
                vault_note=paper.note_id,
                vault_review_status=paper.review_status,
            )
        )

    by_source: dict[str, int] = {}
    for item in items:
        by_source[item.source] = by_source.get(item.source, 0) + 1
    summary = LedgerSummary(
        vault_attached=root is not None,
        in_vault=len(papers),
        staged=sum(1 for item in items if item.status in ("staged", "import_failed")),
        # A staged paper the AI could not match to its claimed title needs a
        # human look before import, just as a failed import does.
        needs_attention=sum(
            1
            for item in items
            if item.status in ("import_failed", "rejected")
            or (item.status == "staged" and item.ai_check_status == "mismatch")
        ),
        by_source=by_source,
    )
    return SecondBrainLedger(summary=summary, items=items)


def _relative(root: Path | None, path: Path) -> str:
    if root is None:
        return str(path)
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)
