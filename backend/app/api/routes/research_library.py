from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse

from app.api.dependencies import get_current_user
from app.schemas.auth import AuthUser
from app.schemas.research_library import MarkdownPaperList
from app.services.second_brain.markdown_papers import (
    get_markdown_paper,
    get_paper_pdf,
    list_markdown_papers,
)
from app.services.second_brain.vault import vault_status

router = APIRouter(prefix="/research-library", tags=["research-library"])


@router.get("/vault")
async def get_vault_status(
    current_user: AuthUser = Depends(get_current_user),
) -> dict:
    """Report whether the Second Brain vault is attached and how much it holds.

    Grounding degrades quietly when the vault is missing — no excerpts simply
    looks like no evidence — so operators need one place to see that it is
    actually connected.
    """
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=403, detail="Research library access denied")
    return vault_status()


@router.get("/markdown-papers", response_model=MarkdownPaperList)
async def get_markdown_paper_catalogue(
    current_user: AuthUser = Depends(get_current_user),
) -> MarkdownPaperList:
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=403, detail="Research paper access denied")
    return list_markdown_papers()


@router.get("/markdown-papers/{paper_id}")
async def get_markdown_paper_content(
    paper_id: str,
    current_user: AuthUser = Depends(get_current_user),
) -> Response:
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=403, detail="Research paper access denied")
    try:
        item, content = get_markdown_paper(paper_id)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Research paper not found") from exc
    return Response(
        content=content,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'inline; filename="{item.id}.md"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/markdown-papers/{paper_id}/pdf")
async def get_markdown_paper_pdf(
    paper_id: str,
    download: bool = Query(False, description="Send as an attachment instead of inline"),
    current_user: AuthUser = Depends(get_current_user),
) -> FileResponse:
    """Serve the original PDF a Markdown paper was converted from, read-only."""
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=403, detail="Research paper access denied")
    try:
        _item, path = get_paper_pdf(paper_id)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=404, detail="Original PDF not found for this paper") from exc
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=path.name,
        content_disposition_type="attachment" if download else "inline",
        headers={"X-Content-Type-Options": "nosniff"},
    )
