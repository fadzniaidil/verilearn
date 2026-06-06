from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response, status
from psycopg import Connection

from app.db.connection import get_connection
from app.schemas.crawler import CrawlerItemList, CrawlerJobCreate, CrawlerJobDetail
from app.services.references.job_crawler import (
    get_crawler_job,
    list_crawler_items,
    run_crawler_job,
)

router = APIRouter(prefix="/crawler", tags=["crawler"])


@router.post("/jobs", response_model=CrawlerJobDetail, status_code=status.HTTP_201_CREATED)
async def post_crawler_job(
    payload: CrawlerJobCreate,
    connection: Connection = Depends(get_connection),
) -> CrawlerJobDetail:
    try:
        return run_crawler_job(connection, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/jobs/{job_id}", response_model=CrawlerJobDetail)
async def get_crawler_job_detail(
    job_id: str,
    connection: Connection = Depends(get_connection),
) -> CrawlerJobDetail:
    try:
        return get_crawler_job(connection, job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Crawler job not found") from exc


@router.get("/items", response_model=CrawlerItemList)
async def get_crawler_items(
    job_id: str | None = None,
    review_status: str | None = None,
    status: str | None = None,
    limit: int = 50,
    connection: Connection = Depends(get_connection),
) -> CrawlerItemList:
    return list_crawler_items(
        connection,
        job_id=job_id,
        review_status=review_status,
        status=status,
        limit=limit,
    )


@router.get("/artifacts/{artifact_id}/markdown")
async def get_crawler_artifact_markdown(
    artifact_id: str,
    connection: Connection = Depends(get_connection),
) -> Response:
    row = connection.execute(
        """
        SELECT markdown_path, markdown_status
        FROM crawler_artifacts
        WHERE id = %s
        """,
        (artifact_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Crawler artifact not found")
    if row["markdown_status"] != "converted" or not row["markdown_path"]:
        raise HTTPException(status_code=422, detail="Crawler artifact Markdown is not available")

    return Response(
        content=Path(row["markdown_path"]).read_text(encoding="utf-8"),
        media_type="text/markdown",
    )
