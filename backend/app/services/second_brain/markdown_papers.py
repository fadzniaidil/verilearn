import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.schemas.research_library import MarkdownPaperList, MarkdownPaperSummary

MAX_MARKDOWN_BYTES = 20 * 1024 * 1024


def list_markdown_papers() -> MarkdownPaperList:
    root = settings.second_brain_paper_md_dir.resolve()
    if not root.exists():
        return MarkdownPaperList(items=[])
    scanned = [scan_markdown_paper(root, path) for path in root.rglob("*.md") if path.is_file()]
    pdf_root = paper_pdf_root()
    items = []
    for summary, absorbed in deduplicate(scanned):
        summary.pdf_available = _pdf_path(pdf_root, [summary, *absorbed]) is not None
        items.append(summary)
    items.sort(key=lambda item: (-(item.year or 0), item.title.casefold(), item.relative_path))
    return MarkdownPaperList(items=items)


def deduplicate(
    scanned: list[tuple[MarkdownPaperSummary, str]],
) -> list[tuple[MarkdownPaperSummary, list[MarkdownPaperSummary]]]:
    """Collapse re-ingests of the same paper under different filenames.

    The same source paper is often converted twice - once under its spelled-out
    title and once under a truncated or publisher-id filename - producing two
    Markdown files that are either byte-identical or textually equivalent. Two
    keys catch both cases: the content hash, and the normalized title plus year.

    Returns each surviving paper with the duplicates it absorbed, most preferred
    variant first, so callers can report or quarantine what was dropped.
    """
    groups: dict[tuple[str, str], list[tuple[MarkdownPaperSummary, str]]] = {}
    aliases: dict[tuple[str, str], tuple[str, str]] = {}

    for record in sorted(scanned, key=lambda entry: _preference(entry[0])):
        summary, content_hash = record
        keys: list[tuple[str, str]] = [("sha256", content_hash)]
        title_key = _title_key(summary)
        if title_key is not None:
            keys.append(title_key)
        matched = list(dict.fromkeys(aliases[key] for key in keys if key in aliases))
        target = matched[0] if matched else keys[0]
        groups.setdefault(target, [])
        for absorbed in matched[1:]:
            # One record can bridge two groups - same bytes as one, same title as
            # another. Fold the rest into the first so they stay a single paper.
            groups[target].extend(groups.pop(absorbed))
            aliases.update({key: target for key, value in aliases.items() if value == absorbed})
        groups[target].append(record)
        for key in keys:
            aliases[key] = target

    ranked = [sorted(members, key=lambda entry: _preference(entry[0])) for members in groups.values()]
    return [(members[0][0], [summary for summary, _ in members[1:]]) for members in ranked]


COPY_SUFFIX = re.compile(r"\s\(\d+\)$")


def _preference(summary: MarkdownPaperSummary) -> tuple[int, int, int, str]:
    """Rank variants of one paper; lowest sorts first and wins the group.

    A year collection is more useful to the reader than the REF/META dumping
    grounds, a "name (1).md" file is a stray download rather than the original,
    and the larger file is the more complete conversion.
    """
    collection_rank = 0 if summary.year is not None else (1 if summary.collection != "root" else 2)
    stem = summary.relative_path.rsplit("/", 1)[-1].removesuffix(".md")
    return (collection_rank, 1 if COPY_SUFFIX.search(stem) else 0, -summary.size_bytes, summary.relative_path)


MIN_DISTINCTIVE_TITLE_WORDS = 8


def _title_key(summary: MarkdownPaperSummary) -> tuple[str, str] | None:
    """Key a paper by its title and year, or None when the title cannot carry it.

    Heading extraction often lands on a journal banner rather than the paper
    title - "Computers & Security", "Contents lists available at ScienceDirect",
    "Review". Those repeat across unrelated papers, so merging on them would fuse
    distinct works. Real paper titles in this corpus run well past eight words;
    banners do not, so short headings are left to the content hash alone.
    """
    words = re.sub(r"[^a-z0-9]+", " ", summary.title.casefold()).split()
    if len(words) < MIN_DISTINCTIVE_TITLE_WORDS:
        return None
    return ("title-year", f"{' '.join(words)}|{summary.year or ''}")


def paper_pdf_root() -> Path | None:
    configured = settings.second_brain_paper_pdf_dir.strip()
    if configured:
        root = Path(configured)
    elif settings.second_brain_vault_dir.strip():
        root = Path(settings.second_brain_vault_dir) / "paper_process" / "paper_pdf"
    else:
        return None
    root = root.expanduser().resolve()
    return root if root.is_dir() else None


def _pdf_path(pdf_root: Path | None, variants: list[MarkdownPaperSummary]) -> Path | None:
    """The original PDF for a paper, found by its Markdown path.

    The vault converts `paper_pdf/<path>.pdf` to `paper_md/<path>.md`, so the
    relative path is the link. A deduplicated paper tries every variant it
    absorbed, and each spelling with spaces and underscores swapped, because
    re-ingests renamed one but not the other. No match is reported, not guessed.
    """
    if pdf_root is None:
        return None
    for variant in variants:
        stem = variant.relative_path.removesuffix(".md")
        for candidate in dict.fromkeys((stem, stem.replace(" ", "_"), stem.replace("_", " "))):
            path = (pdf_root / f"{candidate}.pdf").resolve()
            if path.is_relative_to(pdf_root) and path.is_file() and not path.is_symlink():
                return path
    return None


def get_paper_pdf(paper_id: str) -> tuple[MarkdownPaperSummary, Path]:
    root = settings.second_brain_paper_md_dir.resolve()
    scanned = [scan_markdown_paper(root, path) for path in root.rglob("*.md") if path.is_file()]
    for summary, absorbed in deduplicate(scanned):
        if summary.id == paper_id:
            path = _pdf_path(paper_pdf_root(), [summary, *absorbed])
            if path is None:
                raise KeyError(paper_id)
            return summary, path
    raise KeyError(paper_id)


def get_markdown_paper(paper_id: str) -> tuple[MarkdownPaperSummary, str]:
    catalogue = list_markdown_papers().items
    item = next((candidate for candidate in catalogue if candidate.id == paper_id), None)
    if item is None:
        raise KeyError(paper_id)
    root = settings.second_brain_paper_md_dir.resolve()
    path = (root / item.relative_path).resolve(strict=True)
    if not path.is_relative_to(root) or path.is_symlink() or path.stat().st_size > MAX_MARKDOWN_BYTES:
        raise ValueError("Markdown paper is outside the configured collection or too large")
    return item, path.read_text(encoding="utf-8", errors="replace")


def scan_markdown_paper(root: Path, path: Path) -> tuple[MarkdownPaperSummary, str]:
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(root) or path.is_symlink():
        raise ValueError("Invalid Markdown paper path")
    stat = resolved.stat()
    if stat.st_size > MAX_MARKDOWN_BYTES:
        raise ValueError(f"Markdown paper exceeds {MAX_MARKDOWN_BYTES} bytes")
    relative = resolved.relative_to(root).as_posix()
    text = resolved.read_text(encoding="utf-8", errors="replace")
    heading = re.search(r"^#{1,2}\s+(.+?)\s*$", text, re.MULTILINE)
    title = heading.group(1).strip() if heading else resolved.stem.replace("_", " ")
    paragraphs = [
        re.sub(r"\s+", " ", part).strip()
        for part in re.split(r"\n\s*\n", text)
        if part.strip() and not part.lstrip().startswith(("#", "<!--"))
    ]
    excerpt = (paragraphs[0][:280] if paragraphs else "No summary text available.")
    first_part = relative.split("/", 1)[0]
    year = int(first_part) if re.fullmatch(r"(?:19|20)\d{2}", first_part) else None
    summary = MarkdownPaperSummary(
        id=hashlib.sha256(relative.encode("utf-8")).hexdigest()[:24],
        title=title[:500],
        relative_path=relative,
        collection=first_part if "/" in relative else "root",
        year=year,
        excerpt=excerpt,
        size_bytes=stat.st_size,
        modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    )
    content_hash = hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest()
    return summary, content_hash
