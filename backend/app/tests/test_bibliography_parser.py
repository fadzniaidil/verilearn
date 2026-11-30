"""Bibliography extraction from the Markdown review copy of a converted thesis.

Each case is a shape real FYP theses produced through Docling, with synthetic
text standing in for the students' references.
"""

from pathlib import Path

from app.services.parsing.docx_parser import MAX_REFERENCE_CHARS, MAX_REFERENCE_ENTRIES, parse_markdown, parse_paragraphs


def _parse(tmp_path: Path, markdown: str):
    path = tmp_path / "thesis.md"
    path.write_text(markdown, encoding="utf-8")
    return parse_markdown(path, source_format="pdf")


def test_a_bulleted_list_without_blank_lines_is_one_entry_per_item(tmp_path: Path) -> None:
    parsed = _parse(
        tmp_path,
        "## REFERENCES\n\n"
        "- Smith, J. (2021). Detecting fabricated references. Journal of Integrity, 3(2), 1-9.\n"
        "- Lee, K. (2019). An introduction to statistical learning. Springer.\n"
        "- Tan, A. (2023). Denial-of-service defences. Computers & Security, 120, 102.\n",
    )
    assert [reference.publication_year for reference in parsed.references] == [2021, 2019, 2023]


def test_list_of_references_heading_is_recognized(tmp_path: Path) -> None:
    parsed = _parse(
        tmp_path,
        "## LIST OF REFERENCES\n\nSmith, J. (2021). A real reference.\n",
    )
    assert len(parsed.references) == 1


def test_html_entities_are_decoded(tmp_path: Path) -> None:
    parsed = _parse(tmp_path, "## REFERENCES\n\nVerma, A., &amp; Chaudhary, S. (2017). Black box &amp; white box testing.\n")
    assert parsed.references[0].raw_text == "Verma, A., & Chaudhary, S. (2017). Black box & white box testing."


def test_the_bibliography_ends_at_an_appendix_heading(tmp_path: Path) -> None:
    parsed = _parse(
        tmp_path,
        "## REFERENCES\n\nSmith, J. (2021). A real reference.\n\n"
        "## Appendix A\n\nSemester 02, 2025/2026 Software Requirements Specification\n\n"
        "## 1.4 References\n\nIEEE (1998). Recommended practice for software requirements.\n",
    )
    assert [reference.raw_text for reference in parsed.references] == ["Smith, J. (2021). A real reference."]


def test_an_appended_document_title_ends_the_bibliography(tmp_path: Path) -> None:
    """No "Appendix" heading at all: the next non-reference heading ends the list."""
    parsed = _parse(
        tmp_path,
        "## REFERENCES\n\nSmith, J. (2021). A real reference.\n\n"
        "## 13. Anand et al (2021). Optimal sprint length determination.\n\n"
        "## Software Requirements Specification (SRS)\n\n"
        "Semester 02, 2025/2026 Bangladesh High Commission booking system\n",
    )
    assert len(parsed.references) == 2
    assert parsed.references[1].publication_year == 2021


def test_overlong_entries_are_skipped_and_flagged(tmp_path: Path) -> None:
    merged = "GeeksforGeeks (2024). Component diagrams. " + "filler text " * (MAX_REFERENCE_CHARS // 10)
    parsed = _parse(tmp_path, f"## REFERENCES\n\nSmith, J. (2021). A real reference.\n\n{merged}\n")
    assert len(parsed.references) == 1
    assert "overlong_bibliography_entries_skipped" in parsed.uncertainty_flags


def test_suspiciously_large_bibliography_is_capped_and_flagged() -> None:
    entries = [f"Author {index} (2021). A source." for index in range(MAX_REFERENCE_ENTRIES + 1)]
    parsed = parse_paragraphs(
        ["REFERENCES", *entries], source_format="pdf", bibliography_blocks_are_entries=True,
    )
    assert len(parsed.references) == MAX_REFERENCE_ENTRIES
    assert "bibliography_entry_limit_exceeded" in parsed.uncertainty_flags
