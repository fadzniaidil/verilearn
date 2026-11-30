from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# The repository root, resolved from this file rather than the working
# directory: the backend is launched with `uv run --directory backend`, so its
# cwd is `backend/` while `.env` and `.env.example` live one level up.
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime configuration.

    Values come from the process environment first, then `.env` at the repository
    root. `.env.example` and ARCHITECTURE.md have always documented that file as
    the place to put credentials and the vault path, but nothing loaded it -
    every value in it was silently ignored and the defaults below won instead.

    `extra="ignore"` because `.env` also carries keys this model does not model
    (POSTGRES_PASSWORD is consumed by the database, not by the application), and
    an unknown key should not stop the backend from starting.
    """

    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "VERILEARN API"
    app_version: str = "0.1.0"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    database_url: str = "postgresql://root@localhost:5432/verilearn"
    upload_dir: Path = Path("storage/uploads")
    max_upload_size_bytes: int = 50 * 1024 * 1024
    # OCR of a long, mostly scanned thesis can run for hours. Keep uploads
    # responsive; oversized OCR jobs are stored but marked for manual review.
    pdf_ocr_max_pages: int = 100
    pdf_ocr_timeout_seconds: int = 600
    crawler_download_dir: Path = Path("storage/reference-crawler-downloads")
    # Supervisor-approved PDFs waiting for the Second Brain vault's own
    # `vault_manager.py` to import them. VERILEARN never writes into the vault.
    second_brain_staging_dir: Path = Path("storage/second-brain-staging")
    second_brain_storage_dir: Path = Path("storage/second-brain")
    second_brain_paper_md_dir: Path = Path("second_brain_seed/paper_md")
    # Original PDFs behind the Markdown papers, mirrored by relative path. Blank
    # means <SECOND_BRAIN_VAULT_DIR>/paper_process/paper_pdf, where the vault's
    # own conversion pipeline keeps them.
    second_brain_paper_pdf_dir: str = ""
    # Root of the Obsidian research vault that backs the Second Brain. VERILEARN
    # reads it; ingestion and auditing belong to that repository's own CLI. Blank
    # means no vault is attached, and grounding reports itself unavailable rather
    # than silently returning no evidence.
    second_brain_vault_dir: str = ""
    # Interpreter that runs the vault's own `vault_manager.py`. Blank means
    # <SECOND_BRAIN_VAULT_DIR>/.venv/bin/python, where the vault keeps Docling.
    second_brain_python: str = ""
    # Docling converts a paper in minutes; a batch import gets an hour.
    vault_import_timeout_seconds: float = 3600.0
    vault_tool_timeout_seconds: float = 600.0
    # Minimum lexical overlap before a vault paragraph counts as evidence for a
    # claim. Without a floor, retrieval returned its top three paragraphs however
    # weak the match, so an off-domain corpus produced confident-looking
    # "evidence" panels of unrelated papers. An exact DOI match bypasses this: it
    # is an identity match, not a lexical guess.
    #
    # 0.6 is a starting value, not a validated one - like the routing threshold,
    # it needs outcome data before anyone can call it correct.
    vault_min_relevance: float = 0.6
    # Routing thresholds. Configurable because they decide whether a draft is
    # approved without a human, and that is a policy call an institution should
    # be able to change without a code deploy. Both plan documents list the
    # confidence threshold as an open decision; these are the current defaults,
    # not a settled answer. The value in force is recorded on every risk
    # assessment (risk_assessments.high_confidence_threshold).
    high_confidence_threshold: float = 0.82
    # Citation-to-reference coverage at which relevance scores full marks, used
    # only when no claim analysis has run.
    high_coverage_threshold: float = 0.85
    crossref_base_url: str = "https://api.crossref.org"
    crossref_mailto: str | None = None
    crossref_timeout_seconds: float = 10.0
    openalex_base_url: str = "https://api.openalex.org"
    semantic_scholar_base_url: str = "https://api.semanticscholar.org/graph/v1"
    # Optional: Semantic Scholar works without a key on a shared, throttled pool.
    semantic_scholar_api_key: str = ""
    # Optional: CORE aggregates institutional repositories, where author-accepted
    # manuscripts of paywalled articles often live. Free key from core.ac.uk.
    core_api_key: str = ""
    core_base_url: str = "https://api.core.ac.uk/v3"
    openalex_mailto: str | None = None
    arxiv_base_url: str = "https://export.arxiv.org/api/query"
    unpaywall_email: str = "agent@verilearn.org"
    scopus_api_key: str = ""
    ieee_xplore_api_key: str = ""
    serpapi_api_key: str = ""
    springer_api_key: str = ""
    crawler_request_timeout_seconds: float = 15.0
    ai_claim_analysis_enabled: bool = False
    ai_claim_batch_size: int = 25
    # Upper bound on claims sent to the model in one run. Vault grounding matches
    # nearly every claim, so an unbounded run on a full thesis means hundreds of
    # assessments and a CLI invocation per batch. The cap keeps a run finishable;
    # `_prioritise_for_ai` decides which claims are worth the budget.
    ai_claim_max_claims: int = 60

    # The only AI provider. It authenticates through the CLI's own signed-in
    # session, so the application stores no AI credential at all — and only
    # works where the `claude` binary is installed and signed in for the process
    # running the backend.
    claude_cli_path: str = "claude"
    claude_cli_model: str = "claude-sonnet-5-5"
    # Run the hallucination check automatically when a version is uploaded.
    #
    # On by default: a draft nobody checked looks exactly like a clean one to a
    # supervisor, and requiring a student to find a separate button is how that
    # happens. Off in the test suite, where every upload would otherwise call
    # the real Claude CLI - slow, non-deterministic, and a hard dependency on
    # the binary being installed wherever tests run.
    auto_verify_on_upload: bool = True
    # THE_COUNCIL escalation. Six model calls against one, so it is spent only
    # on references a single model could not settle - see services/council.py.
    council_escalation_enabled: bool = True
    # Below this, an assessment is treated as unsettled regardless of its
    # verdict. Set against observed output: single-model checks on unconfirmable
    # references have been returning 0.35-0.50, which is precisely the band
    # where a supervisor gets no help from the number alone.
    council_escalation_confidence: float = 0.55
    claude_cli_timeout_seconds: float = 180.0
    # Codex, the second local CLI provider. Same shape as Claude Code: a local
    # binary using its own signed-in session, so still no stored credential.
    codex_cli_path: str = "codex"
    # Empty means "whatever `~/.codex/config.toml` is set to". That is the only
    # default that works everywhere: which models an account may use varies, and
    # a wrong name is rejected at the request with a 400. An administrator can
    # still name one explicitly - Test connection is what proves it.
    codex_cli_model: str = ""
    codex_cli_timeout_seconds: float = 180.0
    session_secret: str = "development-only-change-me"
    session_cookie_secure: bool = False
    session_max_age_seconds: int = 8 * 60 * 60
    crawler_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )


settings = Settings()
