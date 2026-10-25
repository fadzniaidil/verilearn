import html
import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document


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
        from docling.datamodel.accelerator_options import AcceleratorOptions
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.startswith("docling"):
            raise RuntimeError(
                "Docling document conversion is not installed. Install the "
                "`document-conversion` optional dependency on a supported platform "
                "to convert PDF uploads."
            ) from exc
        raise

    pdf_options = PdfPipelineOptions(
        accelerator_options=AcceleratorOptions(device="cpu"),
    )

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options),
        },
    )
    result = converter.convert(str(path))
    body = result.document.export_to_markdown()

    return _markdown_document(
        title=original_filename,
        source_format=source_format,
        parser_engine="docling",
        body=body,
        warnings=[],
    )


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
