import logging
import os
import re
from pathlib import Path
from urllib.parse import urljoin

import httpx

from app.core.config import settings
from app.services.references.crawler_sources import PdfLinkParser, UnpaywallService, arxiv_abs_to_pdf_url

logger = logging.getLogger("verilearn.reference_pdf_downloader")


class PDFDownloader:
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        cleaned = re.sub(r'[\\/*?:"<>|]', "", filename)
        return cleaned.replace(" ", "_")[:100]

    @staticmethod
    def extract_doi(url: str) -> str | None:
        doi_match = re.search(r"(10\.\d{4,9}/[-._;()/:A-Z0-9]+)", url, re.IGNORECASE)
        return doi_match.group(1) if doi_match else None

    @classmethod
    async def resolve_pdf_url(cls, url: str) -> dict:
        if url.lower().endswith(".pdf") or "/pdf" in url.lower():
            return {"pdf_url": url, "evidence_json": {"resolver": "direct_pdf_url"}}
        if "arxiv.org/abs/" in url:
            return {
                "pdf_url": arxiv_abs_to_pdf_url(url),
                "oa_status": "gold",
                "landing_page_url": url,
                "evidence_json": {"resolver": "arxiv_abs_to_pdf"},
            }

        doi = cls.extract_doi(url)
        if doi:
            resolved = await UnpaywallService.resolve_doi(doi)
            if resolved.get("status") == "valid" and resolved.get("pdf_url"):
                return {
                    "pdf_url": resolved["pdf_url"],
                    "oa_status": resolved.get("oa_status"),
                    "license": resolved.get("license"),
                    "landing_page_url": resolved.get("landing_page_url"),
                    "evidence_json": {"resolver": "unpaywall", "unpaywall": resolved.get("evidence_json", {})},
                }

        discovered = await cls._discover_pdf_link(url)
        return {
            "pdf_url": discovered or url,
            "landing_page_url": url,
            "evidence_json": {"resolver": "landing_page_pdf_link" if discovered else "original_url_fallback"},
        }

    @classmethod
    async def download_pdf(cls, url: str, paper_title: str) -> dict:
        settings.crawler_download_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{cls.sanitize_filename(paper_title)}.pdf"
        filepath = settings.crawler_download_dir / filename

        if filepath.exists():
            return {
                "status": "success",
                "message": "File already exists locally",
                "filename": filename,
                "filepath": str(filepath),
                "file_size_bytes": filepath.stat().st_size,
            }

        resolved = await cls.resolve_pdf_url(url)
        result = await cls._execute_binary_download(resolved["pdf_url"], filepath, filename)
        result["oa_status"] = resolved.get("oa_status")
        result["license"] = resolved.get("license")
        result["landing_page_url"] = resolved.get("landing_page_url")
        result["evidence_json"] = resolved.get("evidence_json", {})
        return result

    @classmethod
    async def _discover_pdf_link(cls, url: str) -> str | None:
        headers = {
            "User-Agent": settings.crawler_user_agent,
            "Accept": "text/html,application/xhtml+xml",
        }
        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
            if response.status_code != 200:
                return None
            parser = PdfLinkParser(url)
            parser.feed(response.text)
            return urljoin(url, parser.links[0]) if parser.links else None
        except Exception as exc:
            logger.warning("PDF link discovery failed for %s: %s", url, exc)
            return None

    @classmethod
    async def _execute_binary_download(cls, url: str, filepath: Path, filename: str) -> dict:
        headers = {
            "User-Agent": settings.crawler_user_agent,
            "Accept": "application/pdf,application/octet-stream,text/html",
        }
        try:
            async with httpx.AsyncClient(timeout=settings.crawler_request_timeout_seconds, follow_redirects=True) as client:
                response = await client.get(url, headers=headers)
            if response.status_code != 200:
                return {
                    "status": "failed",
                    "message": f"Server returned HTTP status code {response.status_code}",
                    "url": url,
                }

            content_type = response.headers.get("Content-Type", "").lower()
            if "html" in content_type and b"%PDF" not in response.content[:100]:
                return {
                    "status": "failed",
                    "message": "Resolved link returned HTML rather than an open-access PDF.",
                    "url": url,
                }

            with open(filepath, "wb") as file:
                file.write(response.content)

            return {
                "status": "success",
                "filename": filename,
                "filepath": os.fspath(filepath),
                "file_size_bytes": len(response.content),
                "url": url,
            }
        except Exception as exc:
            return {
                "status": "failed",
                "message": f"Connection exception: {exc}",
                "url": url,
            }
