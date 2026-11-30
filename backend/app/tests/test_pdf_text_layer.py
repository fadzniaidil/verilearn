"""The fast PDF path is only used when nearly every page has searchable text."""

import sys
from types import SimpleNamespace

import pytest

from app.services.parsing.markdown_converter import _convert_pdf_text_layer, _convert_with_docling, _join_pdf_reference_lines
from app.services.parsing.docx_parser import parse_markdown, parse_paragraphs


class _Page:
    def __init__(self, text: str):
        self.text = text

    def get_textpage(self):
        return SimpleNamespace(get_text_range=lambda: self.text, close=lambda: None)

    def close(self):
        pass


class _Document(list):
    def close(self):
        pass


def test_searchable_pdf_uses_text_layer(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(PdfDocument=lambda _: _Document([
        _Page("REFERENCES\nSmith, J. (2021). A real reference.")
    ])))
    result = _convert_pdf_text_layer(tmp_path / "sample.pdf", original_filename="sample.pdf")
    assert result is not None
    assert result.parser_engine == "pypdfium2-text"
    assert result.warnings == ["pdf_text_layer_only"]


def test_partly_scanned_pdf_requires_docling(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(PdfDocument=lambda _: _Document([
        _Page("A searchable page with enough text."), _Page("")
    ])))
    assert _convert_pdf_text_layer(tmp_path / "sample.pdf", original_filename="sample.pdf") is None


def test_large_scanned_pdf_defers_ocr_before_starting_worker(monkeypatch, tmp_path):
    from app.services.parsing import markdown_converter

    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(
        PdfDocument=lambda _: _Document([None] * 101)))
    monkeypatch.setattr(markdown_converter.settings, "pdf_ocr_max_pages", 100)
    monkeypatch.setattr(markdown_converter.subprocess, "run", lambda *args, **kwargs: pytest.fail("worker started"))
    with pytest.raises(RuntimeError, match="PDF OCR deferred: 101 pages"):
        _convert_with_docling(tmp_path / "sample.pdf", original_filename="sample.pdf", source_format="pdf")


def test_mostly_searchable_pdf_marks_missing_pages(monkeypatch, tmp_path):
    pages = [_Page("A searchable page with enough text.") for _ in range(9)] + [_Page("")]
    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(PdfDocument=lambda _: _Document(pages)))
    result = _convert_pdf_text_layer(tmp_path / "sample.pdf", original_filename="sample.pdf")
    assert result is not None
    assert "pdf_text_layer_missing_pages:1" in result.warnings


def test_originality_report_wrapper_can_be_omitted_with_explicit_warning(monkeypatch, tmp_path):
    pages = [_Page("") for _ in range(54)]
    pages.append(_Page("Originality Report — Exclude bibliography On"))
    pages.extend(_Page("Thesis content with enough searchable text.") for _ in range(60))
    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(PdfDocument=lambda _: _Document(pages)))
    result = _convert_pdf_text_layer(tmp_path / "sample.pdf", original_filename="sample.pdf")
    assert result is not None
    assert "pdf_text_layer_omitted_leading_pages:55" in result.warnings
    assert "Thesis content" in result.markdown_text
    assert "Originality Report" not in result.markdown_text


def test_wrapped_reference_keeps_doi_with_its_work():
    lines = [
        "REFERENCES",
        "Debets, T., Banihashem, S.K.,",
        "G. and Camp, G. (2025) Chatbots in education.",
        "105323. doi: 10.1016/j.compedu.2025.105323.",
        "Firebase (2026a) Firebase Authentication.",
    ]
    paragraphs = _join_pdf_reference_lines(lines)
    parsed = parse_paragraphs(paragraphs, source_format="pdf")
    assert len(parsed.references) == 2
    assert parsed.references[0].doi == "10.1016/j.compedu.2025.105323"
    assert parsed.references[1].publication_year == 2026


def test_text_layer_keeps_yearless_web_references(tmp_path):
    review = tmp_path / "review.md"
    review.write_text(
        "# sample.pdf\n\n> Converted from `pdf` for VERILEARN review. "
        "Parser engine: `pypdfium2-text`.\n\n"
        "REFERENCES\n\nSmith, J. (2021). A book.\n\n"
        "Playwright documentation. https://playwright.dev/\n"
    )
    parsed = parse_markdown(review, source_format="pdf")
    assert len(parsed.references) == 2
    assert parsed.references[1].publication_year is None


def test_appended_requirements_document_ends_pdf_bibliography():
    paragraphs = _join_pdf_reference_lines([
        "REFERENCES", "Smith, J. (2021). A real source.",
        "Software Requirements Specification", "Revision Page",
        "Requirements changed in 2026.",
    ])
    parsed = parse_paragraphs(
        [item.removeprefix("## ") for item in paragraphs], source_format="pdf",
        heading_indices={paragraphs.index("## Software Requirements Specification")},
        bibliography_blocks_are_entries=True,
    )
    assert len(parsed.references) == 1
