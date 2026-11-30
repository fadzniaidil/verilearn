import html
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from docx import Document

from app.core.config import settings


@dataclass(frozen=True)
class MarkdownConversionResult:
    markdown_text: str
    source_format: str
    parser_engine: str
    warnings: list[str]


def convert_to_markdown(
    path: Path,
    *,
    original_filename: str,
    mime_type: str | None,
) -> MarkdownConversionResult:
    suffix = path.suffix.lower()
    mime = mime_type or ""

    if suffix == ".docx" or "wordprocessingml.document" in mime:
        return _convert_docx(
            path,
            original_filename=original_filename,
        )
    if suffix == ".pdf" or mime == "application/pdf":
        text_layer = _convert_pdf_text_layer(path, original_filename=original_filename)
        if text_layer is not None:
            return text_layer
        return _convert_with_docling(
            path,
            original_filename=original_filename,
            source_format=suffix.lstrip(".") or _source_format_from_mime(mime),
        )
    if suffix in {".txt", ".md"} or mime.startswith("text/"):
        return _convert_text(
            path,
            original_filename=original_filename,
            source_format=suffix.lstrip(".") or "text",
        )

    text = path.read_text(encoding="utf-8", errors="replace")
    return _markdown_document(
        title=original_filename,
        source_format=suffix.lstrip(".") or "unknown",
        parser_engine="best-effort-text",
        body=_paragraphs_to_markdown([text]),
        warnings=["best_effort_text_decode"],
    )


def write_markdown(path: Path, result: MarkdownConversionResult) -> None:
    path.write_text(result.markdown_text, encoding="utf-8")


def _convert_docx(path: Path, *, original_filename: str) -> MarkdownConversionResult:
    document = Document(path)
    blocks: list[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            blocks.append(_escape_markdown_line(text))

    for table in document.tables:
        rows = [[_escape_markdown_line(cell.text) for cell in row.cells] for row in table.rows]
        if not rows:
            continue
        width = max(len(row) for row in rows)
        normalized = [row + [""] * (width - len(row)) for row in rows]
        blocks.append("\n".join([
            "| " + " | ".join(normalized[0]) + " |",
            "| " + " | ".join(["---"] * width) + " |",
            *("| " + " | ".join(row) + " |" for row in normalized[1:]),
        ]))

    return _markdown_document(
        title=original_filename,
        source_format="docx",
        parser_engine="python-docx",
        body="\n\n".join(blocks),
        warnings=[],
    )


def _convert_with_docling(
    path: Path,
    *,
    original_filename: str,
    source_format: str,
) -> MarkdownConversionResult:
    try:
        import pypdfium2 as pdfium
    except ModuleNotFoundError:
        page_count = None
    else:
        document = pdfium.PdfDocument(str(path))
        try:
            page_count = len(document)
        finally:
            document.close()
    if page_count is not None and page_count > settings.pdf_ocr_max_pages:
        raise RuntimeError(
            f"PDF OCR deferred: {page_count} pages exceeds the configured "
            f"{settings.pdf_ocr_max_pages}-page limit. Supervisor review is required."
        )

    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "docling.md"
        command = [sys.executable, str(Path(__file__).with_name("docling_worker.py")), str(path), str(output)]
        try:
            completed = subprocess.run(
                command, capture_output=True, text=True,
                timeout=settings.pdf_ocr_timeout_seconds, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("PDF OCR timed out; supervisor review is required.") from exc
        if completed.returncode == 42:
            raise RuntimeError(
                "Docling document conversion is not installed. Install the "
                "`document-conversion` optional dependency to convert scanned PDFs."
            )
        if completed.returncode != 0 or not output.exists():
            # stderr can include document text; never surface it in an API response.
            raise RuntimeError("PDF OCR failed; supervisor review is required.")
        body = output.read_text(encoding="utf-8")

    return _markdown_document(
        title=original_filename,
        source_format=source_format,
        parser_engine="docling",
        body=body,
        warnings=[],
    )


def _convert_pdf_text_layer(path: Path, *, original_filename: str) -> MarkdownConversionResult | None:
    """Use a searchable PDF's text before starting the costly layout/OCR pipeline."""
    try:
        import pypdfium2 as pdfium
    except ModuleNotFoundError:
        return None

    document = pdfium.PdfDocument(str(path))
    pages: list[str] = []
    readable_pages = 0
    try:
        for index in range(len(document)):
            page = document[index]
            try:
                text_page = page.get_textpage()
                try:
                    page_text = text_page.get_text_range().strip()
                finally:
                    text_page.close()
            finally:
                page.close()
            pages.append(page_text)
            if len(page_text) >= 20:
                readable_pages += 1
    finally:
        document.close()
    if not pages:
        return None
    start_index = 0
    if readable_pages / len(pages) < 0.85:
        # Some submitted PDFs prepend a largely scanned originality report to a
        # searchable thesis. Only discard that wrapper when an explicit report
        # marker and a strongly readable, substantial suffix agree.
        report_pages = [
            index for index, page in enumerate(pages)
            if "originality report" in page.casefold()
            or "exclude bibliography" in page.casefold()
        ]
        if not report_pages:
            return None
        candidate = report_pages[-1] + 1
        suffix = pages[candidate:]
        if (
            len(suffix) < 50
            or sum(len(page) >= 20 for page in suffix) / len(suffix) < 0.85
            or sum(len(page) >= 20 for page in pages[:candidate]) / candidate > 0.25
        ):
            return None
        start_index = candidate

    selected_pages = pages[start_index:]
    lines = [line.strip() for page in selected_pages for line in page.splitlines() if line.strip()]
    warnings = ["pdf_text_layer_only"]
    if start_index:
        warnings.append(f"pdf_text_layer_omitted_leading_pages:{start_index}")
    missing_pages = sum(len(page) < 20 for page in selected_pages)
    if missing_pages:
        warnings.append(f"pdf_text_layer_missing_pages:{missing_pages}")
    return _markdown_document(
        title=original_filename,
        source_format="pdf",
        parser_engine="pypdfium2-text",
        body=_paragraphs_to_markdown(_join_pdf_reference_lines(lines)),
        warnings=warnings,
    )


_PDF_BIBLIOGRAPHY_HEADINGS = {
    "references", "bibliography", "reference list", "list of references", "works cited",
}
_PDF_REFERENCE_START = re.compile(
    r"^(?!https?://|doi\b|available\b)(?:\[\d+\]\s*)?.{1,160}?"
    r"(?:\([^)]*\b(?:19|20)\d{2}[a-z]?\)|,\s*(?:19|20)\d{2}[a-z]?[.,])",
    re.IGNORECASE,
)
_PDF_AUTHOR_START = re.compile(r"^[^\W\d_][^,]{2,70},\s+[A-Z](?:\.|,|\s)")
_PDF_PUBLICATION_YEAR = re.compile(
    r"(?:\((?:19|20)\d{2}[a-z]?\)|,\s*(?:19|20)\d{2}[a-z]?[.,])", re.IGNORECASE,
)
_PDF_APPENDIX = re.compile(r"^(?:appendix|appendices|attachment|lampiran)\b", re.IGNORECASE)
_PDF_NEW_DOCUMENT = re.compile(
    r"^(?:software requirements specification|system design document|test plan)\b|^(?:revision page|table of contents)$",
    re.IGNORECASE,
)
_PDF_ROMAN_PAGE = re.compile(r"^[ivxlcdm]{1,8}$", re.IGNORECASE)
_PDF_NUMERIC_PAGE = re.compile(r"^\d{1,3}$")
_PDF_EXPORT_PAGE = re.compile(r"^Page \d+ of \d+\b", re.IGNORECASE)
_PDF_TERMINAL_URL = re.compile(r"https?://\S+$", re.IGNORECASE)


def _join_pdf_reference_lines(lines: list[str]) -> list[str]:
    """Keep wrapped PDF bibliography entries together before Markdown parsing."""
    paragraphs: list[str] = []
    current: list[str] = []
    in_bibliography = False
    for line in lines:
        normalized = line.casefold()
        if normalized in _PDF_BIBLIOGRAPHY_HEADINGS:
            if current:
                paragraphs.append(" ".join(current))
                current = []
            paragraphs.append(line)
            in_bibliography = True
            continue
        if in_bibliography and _PDF_APPENDIX.match(line):
            if current:
                paragraphs.append(" ".join(current))
                current = []
            in_bibliography = False
        if in_bibliography and _PDF_NEW_DOCUMENT.match(line):
            if current:
                paragraphs.append(" ".join(current))
                current = []
            paragraphs.append(f"## {line}")
            in_bibliography = False
            continue
        if not in_bibliography:
            paragraphs.append(line)
            continue
        if (_PDF_ROMAN_PAGE.fullmatch(line) or _PDF_NUMERIC_PAGE.fullmatch(line)
                or _PDF_EXPORT_PAGE.match(line)):
            continue
        starts_reference = bool(current) and (
            bool(_PDF_TERMINAL_URL.search(current[-1]) and not line.startswith("http"))
            or bool(_PDF_REFERENCE_START.match(line) and not current[-1].endswith(","))
            or bool(_PDF_AUTHOR_START.match(line) and _PDF_PUBLICATION_YEAR.search(" ".join(current)))
        )
        if current and starts_reference:
            paragraphs.append(" ".join(current))
            current = []
        current.append(line)
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _convert_text(path: Path, *, original_filename: str, source_format: str) -> MarkdownConversionResult:
    text = path.read_text(encoding="utf-8", errors="replace")
    return _markdown_document(
        title=original_filename,
        source_format=source_format,
        parser_engine="text",
        body=_paragraphs_to_markdown(_split_paragraphs(text)),
        warnings=[],
    )


# The provenance line every converted review copy carries. Exported so the
# parser can recognise the system's own output and keep it out of the student's
# text: it is machine-authored, and scoring it as a claim would put words the
# student never wrote in front of a supervisor.
CONVERSION_BANNER_MARKER = "for VERILEARN review. Parser engine:"


def is_conversion_banner(block: str) -> bool:
    """Is this Markdown block the converter's own provenance note?

    Matched on the blockquote marker plus the fixed phrase, not on the whole
    sentence, so a change to the wording around it does not silently stop the
    banner being filtered.
    """
    stripped = block.strip()
    return stripped.startswith(">") and CONVERSION_BANNER_MARKER in stripped


def _markdown_document(
    *,
    title: str,
    source_format: str,
    parser_engine: str,
    body: str,
    warnings: list[str],
) -> MarkdownConversionResult:
    warning_block = ""
    if warnings:
        warning_lines = "\n".join(f"- `{warning}`" for warning in warnings)
        warning_block = f"\n\n## Conversion Notes\n\n{warning_lines}"

    markdown_text = (
        f"# {_escape_markdown_line(title)}\n\n"
        f"> Converted from `{source_format}` for VERILEARN review. "
        f"Parser engine: `{parser_engine}`. "
        "This Markdown artifact is a readable review copy; the original upload remains the audit source.\n\n"
        f"{body.strip() or '_No readable text was extracted._'}"
        f"{warning_block}\n"
    )
    return MarkdownConversionResult(
        markdown_text=markdown_text,
        source_format=source_format,
        parser_engine=parser_engine,
        warnings=warnings,
    )


def _split_paragraphs(text: str) -> list[str]:
    chunks = re.split(r"\n\s*\n|(?<=\.)\s{2,}", text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def _paragraphs_to_markdown(paragraphs: list[str]) -> str:
    return "\n\n".join(_escape_markdown_line(paragraph) for paragraph in paragraphs)


def _escape_markdown_line(text: str) -> str:
    escaped = html.unescape(text).replace("\r", "").strip()
    return re.sub(r"[ \t]+", " ", escaped)


def _source_format_from_mime(mime: str) -> str:
    if mime == "application/pdf":
        return "pdf"
    if "wordprocessingml.document" in mime:
        return "docx"
    return "unknown"
