"""Read the Obsidian research vault that backs the Second Brain.

VERILEARN is a *consumer* of this vault, never its author. Ingestion, synthesis,
and auditing belong to the vault's own tooling (`paper_process/vault_manager.py`
and the Claude Code CLI that drives it). Everything here is read-only, so the two
systems cannot fight over the same files.

The vault has two layers, and grounding needs both:

- **Paper notes** (`vault/wiki/Papers/*.md`) carry the metadata: title, authors,
  year, DOI, citation key, curated Key Evidence rows, and — importantly — the
  `review_status` and `evidence_strength` that say how much a human has actually
  checked.
- **Source markdown** (`source_md` in the frontmatter) is the converted full text
  of the paper. That is where excerpts come from, because a note's synthesis is
  often still a stub while the source text is complete.

Provenance travels with every excerpt. A supervisor reading a flagged claim can
see that the supporting note was AI-generated and rated low-strength, rather than
being handed an excerpt that looks equally authoritative regardless of origin.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from app.core.config import settings

MAX_EXCERPTS = 3
MAX_EXCERPT_CHARS = 1200
MAX_SOURCE_BYTES = 20 * 1024 * 1024

_WORD = re.compile(r"[a-z][a-z0-9'-]+", re.I)
_STOP = {"the", "and", "for", "that", "with", "from", "this", "were", "was", "are", "into", "than", "their"}
_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_DOI_PREFIX = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", re.I)


@dataclass(frozen=True)
class VaultPaper:
    note_id: str
    note_path: Path
    title: str
    authors: tuple[str, ...]
    year: int | None
    doi: str | None
    citation_key: str | None
    review_status: str
    evidence_strength: str
    source_md_path: Path | None


def normalize_doi(value: str | None) -> str | None:
    """Reduce a DOI to a comparable key.

    Strips resolver prefixes and any trailing sentence punctuation: a DOI lifted
    from prose usually ends with the full stop that closed the sentence, and
    treating "10.1000/example." as a different work would break exact matching.
    """
    if not value:
        return None
    cleaned = _DOI_PREFIX.sub("", value.strip()).strip().rstrip(".,;)").strip()
    return cleaned.lower() or None


def vault_root() -> Path | None:
    """The configured vault root, or None when the Second Brain is not attached."""
    raw = settings.second_brain_vault_dir
    if not raw:
        return None
    root = Path(raw).expanduser()
    return root if root.is_dir() else None


def _papers_dir(root: Path) -> Path:
    return root / "vault" / "wiki" / "Papers"


def _safe_child(root: Path, candidate: Path) -> Path | None:
    """Resolve `candidate` and refuse anything outside `root` or symlinked away.

    Frontmatter is authored content: `source_md` is data, not a trusted path.
    """
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, ValueError):
        return None
    if not resolved.is_relative_to(root.resolve()) or resolved.is_symlink():
        return None
    return resolved


def _as_tuple(value) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, str) and value.strip():
        return (value.strip(),)
    return ()


def _parse_note(root: Path, path: Path) -> VaultPaper | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    match = _FRONTMATTER.match(text)
    if not match:
        return None
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return None
    if not isinstance(meta, dict):
        return None

    source_md = meta.get("source_md")
    source_path = _safe_child(root, root / str(source_md)) if source_md else None

    year = meta.get("year")
    return VaultPaper(
        note_id=path.stem,
        note_path=path,
        title=str(meta.get("title") or path.stem).strip(),
        authors=_as_tuple(meta.get("authors")),
        year=int(year) if isinstance(year, int) or (isinstance(year, str) and year.isdigit()) else None,
        doi=normalize_doi(meta.get("doi")),
        citation_key=str(meta["citation_key"]).strip() if meta.get("citation_key") else None,
        review_status=str(meta.get("review_status") or "unknown").strip(),
        evidence_strength=str(meta.get("evidence_strength") or "unknown").strip(),
        source_md_path=source_path,
    )


@lru_cache(maxsize=1)
def _load_papers(root_key: str, generation: int) -> tuple[VaultPaper, ...]:
    root = Path(root_key)
    papers_dir = _papers_dir(root)
    if not papers_dir.is_dir():
        return ()
    notes = (_parse_note(root, path) for path in sorted(papers_dir.glob("*.md")))
    return tuple(note for note in notes if note is not None)


def _generation(root: Path) -> int:
    """Cheap change token so an externally edited vault is picked up.

    The vault is written by another process, so caching on content would mean
    serving stale notes after an ingest. The directory mtime changes whenever a
    note is added or removed; `reload_vault()` covers edits in place.
    """
    try:
        return int(_papers_dir(root).stat().st_mtime)
    except OSError:
        return 0


def load_papers() -> tuple[VaultPaper, ...]:
    root = vault_root()
    if root is None:
        return ()
    return _load_papers(str(root), _generation(root))


def reload_vault() -> None:
    _load_papers.cache_clear()
    _source_index.cache_clear()


def _terms(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(text) if len(word) > 3 and word.lower() not in _STOP}


#: Markers of a bibliography entry rather than prose. Reference lists share
#: almost every term with the claims that cite them, so without this filter they
#: dominate retrieval and hand the model a citation string instead of evidence.
_CITATION_LINE = re.compile(r"^\s*(?:[-*]\s*)?\[?\d{1,3}[\].]")
#: "- He, Y., Lin, J., ..." — an author list opening a reference entry.
_AUTHOR_ENTRY = re.compile(r"^\s*(?:[-*]\s*)?[A-Z][A-Za-z'\u2019-]+,\s*[A-Z]\.")
#: Surname-initial pairs anywhere; three or more means a citation, not a sentence.
_INITIALS = re.compile(r"[A-Z][A-Za-z'\u2019-]+,\s*[A-Z]\.")
_URL = re.compile(r"https?://")
_YEAR_IN_PARENS = re.compile(r"\((?:19|20)\d{2}\)")


def _is_bibliography_like(paragraph: str) -> bool:
    if _CITATION_LINE.match(paragraph) or _AUTHOR_ENTRY.match(paragraph):
        return True
    if len(_URL.findall(paragraph)) >= 2:
        return True
    if len(_INITIALS.findall(paragraph)) >= 3:
        return True
    # Several "(1999)"-style dates in one short block is a reference list, not prose.
    return len(_YEAR_IN_PARENS.findall(paragraph)) >= 3


def _paragraphs(text: str) -> list[str]:
    paragraphs = []
    for part in re.split(r"\n\s*\n", text):
        collapsed = re.sub(r"\s+", " ", part).strip()
        if len(collapsed) < 40 or _is_bibliography_like(collapsed):
            continue
        paragraphs.append(collapsed)
    return paragraphs


@lru_cache(maxsize=512)
def _source_index(path_key: str, mtime: float) -> tuple[tuple[str, frozenset[str]], ...]:
    """Paragraphs of one source paper, each with its term set, cached on mtime.

    Retrieval runs once per claim and a thesis carries hundreds, so anything done
    per (claim x paragraph) dominates. Reading and splitting the corpus each time
    cost gigabytes of I/O; re-tokenising each paragraph each time cost far more
    still. Both are hoisted here so a query is reduced to set intersections.

    Keying on mtime means a paper edited by the vault's own tooling is picked up
    on the next call without a restart.
    """
    try:
        path = Path(path_key)
        if path.stat().st_size > MAX_SOURCE_BYTES:
            return ()
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ()
    return tuple((paragraph, frozenset(_terms(paragraph))) for paragraph in _paragraphs(text))


def _index_for(paper: VaultPaper) -> tuple[tuple[str, frozenset[str]], ...]:
    path = paper.source_md_path
    if path is None:
        return ()
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return ()
    return _source_index(str(path), mtime)


def retrieve_vault_evidence(query_text: str, doi: str | None = None) -> list[dict]:
    """Return up to `MAX_EXCERPTS` grounded excerpts for a claim or reference.

    A DOI match against a vault note is the strongest signal available and is
    scored above lexical overlap, mirroring how a reader would work: find the
    cited paper first, then look inside it.

    The returned shape is deliberately the same one the DB-backed grounding used,
    so the assessment prompts, stored evidence JSON, and supervisor UI did not
    have to change when the Second Brain moved to the vault.
    """
    papers = load_papers()
    if not papers:
        return []

    normalized = normalize_doi(doi)
    query_terms = _terms(query_text)
    if not query_terms:
        return []

    candidates: list[tuple[float, dict]] = []
    for paper in papers:
        exact = bool(normalized and paper.doi and paper.doi == normalized)
        for index, (paragraph, paragraph_terms) in enumerate(_index_for(paper)):
            overlap = len(query_terms & paragraph_terms) / len(query_terms)
            if overlap <= 0:
                continue
            score = overlap + (0.5 if exact else 0.0)
            # An exact DOI match is an identity match - the cited paper itself -
            # so it is never filtered. Everything else must clear the floor:
            # returning the best of a bad set reads to a supervisor as evidence,
            # and "nothing relevant was found" is the more useful answer.
            if not exact and overlap < settings.vault_min_relevance:
                continue
            candidates.append((
                score,
                {
                    "evidence_id": f"{paper.note_id}:{index}",
                    "paper_id": paper.note_id,
                    "paper_title": paper.title,
                    "doi": paper.doi,
                    # Carried so a supervisor can weigh the source: every note in
                    # the vault today is AI-generated and low strength.
                    "review_status": paper.review_status,
                    "evidence_strength": paper.evidence_strength,
                    "exact_reference_match": exact,
                    "retrieval_score": round(min(score, 1.0), 3),
                    "excerpt": paragraph[:MAX_EXCERPT_CHARS],
                },
            ))

    candidates.sort(key=lambda item: (-item[0], item[1]["evidence_id"]))
    return [item for _, item in candidates[:MAX_EXCERPTS]]


def vault_status() -> dict:
    """Operator-facing summary, so an unattached vault is visible not silent."""
    root = vault_root()
    papers = load_papers()
    with_source = sum(1 for paper in papers if paper.source_md_path is not None)
    return {
        "attached": root is not None,
        "root": str(root) if root else None,
        "paper_count": len(papers),
        "papers_with_source_text": with_source,
        "papers_with_doi": sum(1 for paper in papers if paper.doi),
        "human_reviewed": sum(1 for paper in papers if paper.review_status not in {"ai-generated", "unknown"}),
    }
