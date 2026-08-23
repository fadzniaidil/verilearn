from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "VERILEARN API"
    app_version: str = "0.1.0"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    database_url: str = "postgresql://root@localhost:5432/verilearn"
    upload_dir: Path = Path("storage/uploads")
    max_upload_size_bytes: int = 50 * 1024 * 1024
    crawler_download_dir: Path = Path("storage/reference-crawler-downloads")
    second_brain_storage_dir: Path = Path("storage/second-brain")
    second_brain_paper_md_dir: Path = Path("second_brain_seed/paper_md")
    crossref_base_url: str = "https://api.crossref.org"
    crossref_mailto: str | None = None
    crossref_timeout_seconds: float = 10.0
    openalex_base_url: str = "https://api.openalex.org"
    openalex_mailto: str | None = None
    arxiv_base_url: str = "https://export.arxiv.org/api/query"
    unpaywall_email: str = "agent@verilearn.org"
    scopus_api_key: str = ""
    ieee_xplore_api_key: str = ""
    serpapi_api_key: str = ""
    crawler_request_timeout_seconds: float = 15.0
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_claim_model: str = "gpt-5-mini"
    openai_request_timeout_seconds: float = 30.0
    ai_claim_analysis_enabled: bool = False
    ai_claim_batch_size: int = 25
    ai_settings_encryption_key: str = ""
    anthropic_api_key: str = ""
    ollama_api_key: str = ""
    ollama_base_url: str = "https://ollama.com"
    ollama_claim_model: str = "gpt-oss:120b"
    ollama_request_timeout_seconds: float = 120.0
    session_secret: str = "development-only-change-me"
    session_cookie_secure: bool = False
    session_max_age_seconds: int = 8 * 60 * 60
    crawler_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )


settings = Settings()
