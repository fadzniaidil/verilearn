from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "HITL-SVF API"
    app_version: str = "0.1.0"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    database_url: str = "postgresql://root@localhost:5432/hitl_svf"
    upload_dir: Path = Path("storage/uploads")
    crawler_download_dir: Path = Path("storage/reference-crawler-downloads")
    crossref_base_url: str = "https://api.crossref.org"
    crossref_mailto: str | None = None
    crossref_timeout_seconds: float = 10.0
    openalex_base_url: str = "https://api.openalex.org"
    openalex_mailto: str | None = None
    arxiv_base_url: str = "https://export.arxiv.org/api/query"
    unpaywall_email: str = "agent@hitl-svf.org"
    scopus_api_key: str = ""
    ieee_xplore_api_key: str = ""
    serpapi_api_key: str = ""
    crawler_request_timeout_seconds: float = 15.0
    crawler_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )


settings = Settings()
