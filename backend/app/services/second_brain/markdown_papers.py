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
    items = [_summary(root, path) for path in root.rglob("*.md") if path.is_file()]
    items.sort(key=lambda item: (-(item.year or 0), item.title.casefold(), item.relative_path))
    return MarkdownPaperList(items=items)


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


def _summary(root: Path, path: Path) -> MarkdownPaperSummary:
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
    return MarkdownPaperSummary(
        id=hashlib.sha256(relative.encode("utf-8")).hexdigest()[:24],
        title=title[:500],
        relative_path=relative,
        collection=first_part if "/" in relative else "root",
        year=year,
        excerpt=excerpt,
        size_bytes=stat.st_size,
        modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    )
