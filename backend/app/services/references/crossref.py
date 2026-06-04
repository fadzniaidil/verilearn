from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import quote

import httpx

from app.core.config import settings


@dataclass(frozen=True)
class CrossrefWork:
    doi: str | None
    title: str | None
    authors_text: str | None
    publication_year: int | None
    venue: str | None
    raw: dict


@dataclass(frozen=True)
class CrossrefLookup:
    lookup_key: str
    lookup_type: str
    request_url: str
    status_code: int | None
    response_json: dict
    error_message: str | None
    work: CrossrefWork | None


class CrossrefClient:
    def __init__(self) -> None:
        self.base_url = settings.crossref_base_url.rstrip("/")
        self.timeout = settings.crossref_timeout_seconds

    def lookup_by_doi(self, doi: str) -> CrossrefLookup:
        normalized = normalize_doi(doi)
        path = f"/works/{quote(normalized, safe='')}"
        return self._request(path, lookup_key=f"doi:{normalized}", lookup_type="doi")

    def lookup_by_bibliographic_text(self, text: str) -> CrossrefLookup:
        compact = " ".join(text.split())
        params = {"query.bibliographic": compact, "rows": "1"}
        if settings.crossref_mailto:
            params["mailto"] = settings.crossref_mailto
        return self._request(
            "/works",
            params=params,
            lookup_key=f"bibliographic:{compact.lower()}",
            lookup_type="bibliographic",
        )

    def _request(
        self,
        path: str,
        *,
        lookup_key: str,
        lookup_type: str,
        params: dict[str, str] | None = None,
    ) -> CrossrefLookup:
        url = f"{self.base_url}{path}"
        request_url = str(httpx.URL(url, params=params))
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, params=params)
            if response.status_code == 404:
                return CrossrefLookup(
                    lookup_key=lookup_key,
                    lookup_type=lookup_type,
                    request_url=request_url,
                    status_code=response.status_code,
                    response_json={},
                    error_message=None,
                    work=None,
                )
            response.raise_for_status()
            payload = response.json()
            return CrossrefLookup(
                lookup_key=lookup_key,
                lookup_type=lookup_type,
                request_url=request_url,
                status_code=response.status_code,
                response_json=payload,
                error_message=None,
                work=_extract_work(payload, lookup_type),
            )
        except Exception as exc:
            return CrossrefLookup(
                lookup_key=lookup_key,
                lookup_type=lookup_type,
                request_url=request_url,
                status_code=None,
                response_json={},
                error_message=f"{exc.__class__.__name__}: {exc}",
                work=None,
            )


def normalize_doi(doi: str) -> str:
    cleaned = doi.strip().removeprefix("https://doi.org/").removeprefix("http://doi.org/")
    return cleaned.rstrip(".,;").lower()


def title_similarity(left: str | None, right: str | None) -> float:
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, _normalize_text(left), _normalize_text(right)).ratio()


def author_overlap(reference_authors: str | None, matched_authors: str | None) -> float:
    if not reference_authors or not matched_authors:
        return 0.0
    reference_tokens = _name_tokens(reference_authors)
    matched_tokens = _name_tokens(matched_authors)
    if not reference_tokens or not matched_tokens:
        return 0.0
    return len(reference_tokens & matched_tokens) / len(reference_tokens)


def _extract_work(payload: dict, lookup_type: str) -> CrossrefWork | None:
    message = payload.get("message")
    if not isinstance(message, dict):
        return None

    if lookup_type == "bibliographic":
        items = message.get("items")
        if not isinstance(items, list) or not items:
            return None
        message = items[0] if isinstance(items[0], dict) else {}

    titles = message.get("title") or []
    venues = message.get("container-title") or []
    return CrossrefWork(
        doi=normalize_doi(message["DOI"]) if message.get("DOI") else None,
        title=titles[0] if titles else None,
        authors_text=_authors_text(message.get("author")),
        publication_year=_publication_year(message),
        venue=venues[0] if venues else None,
        raw=message,
    )


def _authors_text(authors: object) -> str | None:
    if not isinstance(authors, list):
        return None
    names = []
    for author in authors:
        if not isinstance(author, dict):
            continue
        family = author.get("family")
        given = author.get("given")
        if family and given:
            names.append(f"{family}, {given}")
        elif family:
            names.append(str(family))
    return "; ".join(names) or None


def _publication_year(message: dict) -> int | None:
    for key in ("published-print", "published-online", "published", "issued"):
        date_parts = message.get(key, {}).get("date-parts")
        if isinstance(date_parts, list) and date_parts and date_parts[0]:
            year = date_parts[0][0]
            if isinstance(year, int):
                return year
    return None


def _normalize_text(text: str) -> str:
    return " ".join(text.lower().replace(".", " ").replace(",", " ").split())


def _name_tokens(text: str) -> set[str]:
    stop = {"and", "et", "al"}
    tokens = {
        token.strip(".,;()").lower()
        for token in text.replace("&", " ").split()
        if len(token.strip(".,;()")) >= 3
    }
    return tokens - stop
