from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.crawler import router as crawler_router
from app.api.routes.health import router as health_router
from app.api.routes.navigation import router as navigation_router
from app.api.routes.review_queue import router as review_queue_router
from app.api.routes.research_library import router as research_library_router
from app.api.routes.students import router as students_router
from app.api.routes.submissions import router as submissions_router
from app.api.routes.supervisors import router as supervisors_router
from app.api.routes.second_brain import router as second_brain_router
from app.core.config import settings
from app.db.migrate import run_migrations
from app.services.auto_verification import recover_interrupted_runs
from app.services.second_brain.paper_crawl.jobs import recover_interrupted_crawl_jobs
from app.services.second_brain.paper_crawl.stage import recover_interrupted_staging
from app.services.second_brain.vault_cli import recover_interrupted_vault_runs


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    run_migrations()
    # A verification task lives in this process. If the process died mid-run the
    # version is still marked 'running', and the student is shown a spinner that
    # will never resolve - worse than being told the check did not finish, since
    # one invites waiting and the other invites retrying.
    recover_interrupted_runs()
    recover_interrupted_vault_runs()
    recover_interrupted_crawl_jobs()
    recover_interrupted_staging()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth_router, prefix="/api")
    app.include_router(admin_router, prefix="/api")
    app.include_router(crawler_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(navigation_router, prefix="/api")
    app.include_router(submissions_router, prefix="/api")
    app.include_router(review_queue_router, prefix="/api")
    app.include_router(research_library_router, prefix="/api")
    app.include_router(students_router, prefix="/api")
    app.include_router(supervisors_router, prefix="/api")
    app.include_router(second_brain_router, prefix="/api")
    return app


app = create_app()
