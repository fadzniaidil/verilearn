"""Original-PDF lookup for Markdown papers: matched by path, never guessed."""

from datetime import datetime, timezone
from pathlib import Path

from app.schemas.research_library import MarkdownPaperSummary
from app.services.second_brain.markdown_papers import _pdf_path


def _summary(relative_path: str) -> MarkdownPaperSummary:
    return MarkdownPaperSummary(
        id="x", title="t", relative_path=relative_path, collection="root", year=None,
        excerpt="", size_bytes=1, modified_at=datetime.now(timezone.utc),
    )


def test_pdf_matched_by_mirrored_path_and_underscore_spelling(tmp_path: Path) -> None:
    (tmp_path / "2026").mkdir()
    (tmp_path / "2026" / "Paper_One.pdf").write_bytes(b"%PDF-1.7")
    root = tmp_path.resolve()

    assert _pdf_path(root, [_summary("2026/Paper_One.md")]) == root / "2026" / "Paper_One.pdf"
    # A re-ingest that spelled the name with spaces still finds the original.
    assert _pdf_path(root, [_summary("2026/Paper One.md")]) == root / "2026" / "Paper_One.pdf"
    # An absorbed duplicate's path is tried when the survivor's does not match.
    assert _pdf_path(root, [_summary("Other.md"), _summary("2026/Paper_One.md")]) is not None


def test_no_pdf_is_reported_not_guessed(tmp_path: Path) -> None:
    assert _pdf_path(tmp_path.resolve(), [_summary("Missing.md")]) is None
    assert _pdf_path(None, [_summary("Anything.md")]) is None


def test_path_traversal_cannot_escape_pdf_root(tmp_path: Path) -> None:
    (tmp_path / "outside.pdf").write_bytes(b"%PDF-1.7")
    (tmp_path / "pdfs").mkdir()
    assert _pdf_path((tmp_path / "pdfs").resolve(), [_summary("../outside.md")]) is None
