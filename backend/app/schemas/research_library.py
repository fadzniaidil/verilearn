from datetime import datetime

from pydantic import BaseModel


class MarkdownPaperSummary(BaseModel):
    id: str
    title: str
    relative_path: str
    collection: str
    year: int | None
    excerpt: str
    size_bytes: int
    modified_at: datetime
    pdf_available: bool = False


class MarkdownPaperList(BaseModel):
    items: list[MarkdownPaperSummary]
