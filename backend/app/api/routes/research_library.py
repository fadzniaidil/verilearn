from fastapi import APIRouter, Depends, HTTPException, Response
from psycopg import Connection

from app.api.dependencies import get_current_user
from app.db.connection import get_connection
from app.schemas.auth import AuthUser
from app.schemas.research_library import MarkdownPaperList, ResearchLibraryCatalogue
from app.services.second_brain import list_library_catalogue
from app.services.second_brain.markdown_papers import get_markdown_paper, list_markdown_papers

router = APIRouter(prefix="/research-library", tags=["research-library"])


@router.get("/papers", response_model=ResearchLibraryCatalogue)
async def get_research_library_catalogue(
    current_user: AuthUser = Depends(get_current_user),
    connection: Connection = Depends(get_connection),
) -> ResearchLibraryCatalogue:
    if current_user.role not in {"admin", "supervisor"}:
        raise HTTPException(status_code=403, detail="Research library catalogue access denied")
    return list_library_catalogue(connection)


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
