import html
import re
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document

from app.services.parsing.markdown_converter import is_conversion_banner


PARSER_NAME = "docx-basic-citation-parser"
PARSER_VERSION = "0.4.0"

_CITATION_PATTERN = re.compile(
    r"\((?P<citation>(?:[A-Z][A-Za-z'.-]+(?: et al\.)?|[A-Z][A-Za-z'.-]+(?: & [A-Z][A-Za-z'.-]+)?)"
    r"\s*,\s*(?:19|20)\d{2}[a-z]?(?:;\s*[^()]+)*)\)"
)
_NARRATIVE_CITATION_PATTERN = re.compile(
    r"\b(?P<author>[A-Z][A-Za-z'.-]+(?: et al\.)?)\s+\((?P<year>(?:19|20)\d{2}[a-z]?)\)"
)
_YEAR_PATTERN = re.compile(r"\b((?:19|20)\d{2})[a-z]?\b", re.IGNORECASE)
_DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b", re.IGNORECASE)
_BIBLIOGRAPHY_HEADINGS = {
    "references", "bibliography", "reference list", "list of references", "works cited",
}
# The bibliography ends where the appendices begin. Without this, an appended
# SRS or test plan - with its own "References" section - is read as citations.
_APPENDIX_HEADING = re.compile(r"^(?:appendix|appendices|attachment|lampiran)\b", re.IGNORECASE)
# A real reference is a few hundred characters. Anything far longer is merged
# text (a whole appendix, several entries run together); verifying it would
# only produce a false finding against the student.
MAX_REFERENCE_CHARS = 1000
MAX_REFERENCE_ENTRIES = 250


@dataclass(frozen=True)
class ParsedCitation:
    raw_text: str
    normalized_text: str
    context_text: str
    paragraph_index: int
    character_start: int | None
    character_end: int | None
    extraction_confidence: float
    uncertainty_flags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedReference:
    raw_text: str
    title: str | None
    authors_text: str | None
    publication_year: int | None
    doi: str | None
    bibliography_index: int
    extraction_confidence: float
    uncertainty_flags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ParsedDocxDocument:
    source_format: str
    status: str
    extracted_text: str
    paragraph_count: int
    uncertainty_flags: list[str]
    citations: list[ParsedCitation]
    references: list[ParsedReference]


def parse_docx(path: Path) -> ParsedDocxDocument:
    document = Document(path)
    paragraphs: list[str] = []
    headings: set[int] = set()
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style = (paragraph.style.name if paragraph.style is not None else "") or ""
        if style.lower().startswith(("heading", "title")):
            headings.add(len(paragraphs))
        paragraphs.append(text)
    return parse_paragraphs(paragraphs, source_format="docx", heading_indices=headings)


def parse_markdown(path: Path, *, source_format: str = "md") -> ParsedDocxDocument:
    """Parse the Markdown review copy every upload already produces.

    Uploads accept DOCX, PDF, TXT, and Markdown, and each one is converted to a
    Markdown review copy on upload. Parsing that copy is what lets the other
    three formats reach the same citation and bibliography extraction as DOCX,
    rather than being accepted and then silently skipped.

    Markdown syntax is stripped rather than interpreted: the extraction below
    works on plain paragraph text, and a heading's leading hashes or a list
    item's bullet would otherwise end up inside a reference string.
    """
    text = path.read_text(encoding="utf-8", errors="replace")
    paragraphs: list[str] = []
    headings: set[int] = set()
    for block in _split_markdown_blocks(text):
        # The converter's own provenance note is not part of the draft. Left in,
        # it reaches the claim extractor as two well-formed sentences and a
        # supervisor is asked to judge text the system wrote about itself.
        if is_conversion_banner(block):
            continue
        stripped = _strip_markdown(block)
        if not stripped:
            continue
        if _MD_HEADING.match(block):
            headings.add(len(paragraphs))
        paragraphs.append(stripped)
    return parse_paragraphs(
        paragraphs,
        source_format=source_format,
        heading_indices=headings,
        bibliography_blocks_are_entries="Parser engine: `pypdfium2-text`" in text[:500],
    )


def _split_markdown_blocks(text: str) -> list[str]:
    """Blank-line separated blocks, with fenced code removed.

    A bibliography entry wraps across lines in some converters' output, so a
    block is joined into one paragraph rather than split per line.
    """
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped:
            if current:
                blocks.append(" ".join(current))
                current = []
            continue
        # Converters emit a bulleted or numbered reference list as consecutive
        # lines with no blank line between them; each item is its own entry.
        if current and _MD_LIST.match(stripped):
            blocks.append(" ".join(current))
            current = []
        current.append(stripped)
    if current:
        blocks.append(" ".join(current))
    return blocks


_MD_HEADING = re.compile(r"^#{1,6}\s+")
_MD_LIST = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
_MD_QUOTE = re.compile(r"^>\s?")
_MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
_MD_EMPHASIS = re.compile(r"(\*\*|__|\*|_|`)")


def _strip_markdown(block: str) -> str:
    # Converters escape "&" as "&amp;"; left in, it breaks title matching.
    text = html.unescape(block)
    text = _MD_QUOTE.sub("", text)
    text = _MD_HEADING.sub("", text)
    text = _MD_LIST.sub("", text)
    # A markdown link keeps both halves: the label may be the reference title and
    # the target may be the DOI URL, and dropping either loses real metadata.
    text = _MD_LINK.sub(lambda m: f"{m.group(1)} {m.group(2)}".strip(), text)
    text = _MD_EMPHASIS.sub("", text)
    return text.strip()


def parse_paragraphs(
    paragraphs: list[str], *, source_format: str, heading_indices: set[int] | None = None,
    bibliography_blocks_are_entries: bool = False,
) -> ParsedDocxDocument:
    """Citation and bibliography extraction, independent of the source format.

    `heading_indices` marks which paragraphs were headings in the source, as
    positions in the non-empty paragraph list. Callers that know them pass them
    so the bibliography can end at the next section; plain text has none.
    """
    headings = heading_indices or set()
    if any(not (text and text.strip()) for text in paragraphs):
        # Indices refer to non-empty paragraphs; with blanks present they cannot be trusted.
        headings = set()
    nonempty_paragraphs = [text.strip() for text in paragraphs if text and text.strip()]
    bibliography_start = _find_bibliography_start(nonempty_paragraphs)
    body_paragraphs = (
        nonempty_paragraphs[:bibliography_start]
        if bibliography_start is not None
        else nonempty_paragraphs
    )
    citations = _extract_citations(body_paragraphs)
    all_reference_texts = _extract_bibliography_entries(
        nonempty_paragraphs, headings, blocks_are_entries=bibliography_blocks_are_entries,
    )
    candidate_references = all_reference_texts[:MAX_REFERENCE_ENTRIES]
    reference_texts = [text for text in candidate_references if len(text) <= MAX_REFERENCE_CHARS]
    references = [_parse_reference(text, index) for index, text in enumerate(reference_texts, start=1)]

    uncertainty_flags: list[str] = []
    if not citations:
        uncertainty_flags.append("no_citations_detected")
    if not reference_texts:
        uncertainty_flags.append("bibliography_not_detected")
    if len(reference_texts) < len(candidate_references):
        # Recorded, not hidden: a supervisor should know part of the list was unreadable.
        uncertainty_flags.append("overlong_bibliography_entries_skipped")
    if len(all_reference_texts) > MAX_REFERENCE_ENTRIES:
        uncertainty_flags.append("bibliography_entry_limit_exceeded")

    unmatched_references = [
        reference.raw_text
        for reference in references
        if reference.publication_year is None and reference.doi is None
    ]
    if unmatched_references:
        uncertainty_flags.append("some_references_missing_year_and_doi")

    return ParsedDocxDocument(
        source_format=source_format,
        status="needs_review" if uncertainty_flags else "parsed",
        extracted_text="\n\n".join(nonempty_paragraphs),
        paragraph_count=len(nonempty_paragraphs),
        uncertainty_flags=uncertainty_flags,
        citations=citations,
        references=references,
    )


def _extract_citations(paragraphs: list[str]) -> list[ParsedCitation]:
    citations: list[ParsedCitation] = []
    for paragraph_index, text in enumerate(paragraphs):
        for match in _CITATION_PATTERN.finditer(text):
            raw_text = match.group(0)
            citations.append(
                ParsedCitation(
                    raw_text=raw_text,
                    normalized_text=_normalize_citation(raw_text),
                    context_text=_context(text, match.start(), match.end()),
                    paragraph_index=paragraph_index,
                    character_start=match.start(),
                    character_end=match.end(),
                    extraction_confidence=0.86,
                )
            )

        for match in _NARRATIVE_CITATION_PATTERN.finditer(text):
            raw_text = match.group(0)
            citations.append(
                ParsedCitation(
                    raw_text=raw_text,
                    normalized_text=_normalize_citation(f"{match.group('author')}, {match.group('year')}"),
                    context_text=_context(text, match.start(), match.end()),
                    paragraph_index=paragraph_index,
                    character_start=match.start(),
                    character_end=match.end(),
                    extraction_confidence=0.8,
                    uncertainty_flags=["narrative_citation_pattern"],
                )
            )

    return citations


def _extract_bibliography_entries(
    paragraphs: list[str], headings: set[int] | None = None, *, blocks_are_entries: bool = False
) -> list[str]:
    """Entries between the bibliography heading and the next section.

    The list ends at an appendix heading, or at any other heading that is not
    itself a reference - an appended document's title, say. Converters do tag
    some reference lines as headings, so a heading with a year or DOI is kept.
    """
    headings = headings or set()
    entries: list[str] = []
    in_bibliography = False
    current_entry: list[str] = []

    for index, text in enumerate(paragraphs):
        normalized = text.lower().strip()
        if normalized in _BIBLIOGRAPHY_HEADINGS:
            in_bibliography = True
            continue
        if in_bibliography and len(text) <= 80 and _APPENDIX_HEADING.match(normalized):
            break
        if in_bibliography and index in headings and not _looks_like_reference_start(text):
            break

        if not in_bibliography:
            continue

        if blocks_are_entries:
            entries.append(text)
            continue

        if _looks_like_reference_start(text):
            if current_entry:
                entries.append(" ".join(current_entry).strip())
            current_entry = [text]
        elif current_entry:
            current_entry.append(text)
        else:
            current_entry = [text]

    if current_entry:
        entries.append(" ".join(current_entry).strip())

    return [entry for entry in entries if entry]


def _find_bibliography_start(paragraphs: list[str]) -> int | None:
    for index, text in enumerate(paragraphs):
        if text.lower().strip() in _BIBLIOGRAPHY_HEADINGS:
            return index
    return None


def _parse_reference(raw_text: str, bibliography_index: int) -> ParsedReference:
    year_match = _YEAR_PATTERN.search(raw_text)
    doi_match = _DOI_PATTERN.search(raw_text)
    year = int(year_match.group(1)) if year_match else None
    doi = doi_match.group(0).rstrip(".") if doi_match else None
    authors_text = raw_text[: year_match.start()].strip(" .") if year_match else None
    title = _extract_reference_title(raw_text, year_match.end() if year_match else 0)

    uncertainty_flags: list[str] = []
    if year is None:
        uncertainty_flags.append("publication_year_not_detected")
    if doi is None:
        uncertainty_flags.append("doi_not_detected")
    if title is None:
        uncertainty_flags.append("title_not_detected")

    confidence = 0.78
    if year is not None:
        confidence += 0.08
    if doi is not None:
        confidence += 0.08
    if title is None:
        confidence -= 0.16

    return ParsedReference(
        raw_text=raw_text,
        title=title,
        authors_text=authors_text or None,
        publication_year=year,
        doi=doi,
        bibliography_index=bibliography_index,
        extraction_confidence=round(max(0.2, min(confidence, 0.96)), 3),
        uncertainty_flags=uncertainty_flags,
    )


def _looks_like_reference_start(text: str) -> bool:
    return bool(_YEAR_PATTERN.search(text)) or bool(_DOI_PATTERN.search(text))


def _extract_reference_title(raw_text: str, start_index: int) -> str | None:
    tail = raw_text[start_index:].lstrip(") ").strip(" .")
    if not tail:
        return None

    segments = [segment.strip() for segment in tail.split(".") if segment.strip()]
    if not segments:
        return None

    first = segments[0]
    if first.startswith("(") and ")" in first:
        first = first.split(")", 1)[1].strip()

    return first or None


def _normalize_citation(raw_text: str) -> str:
    text = raw_text.strip().strip("()")
    return re.sub(r"\s+", " ", text).lower()


def _context(text: str, start: int, end: int) -> str:
    context_start = max(0, start - 180)
    context_end = min(len(text), end + 180)
    return text[context_start:context_end].strip()
