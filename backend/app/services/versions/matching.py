"""Matching a reference across two versions of the same thesis.

A student edits their bibliography between rounds: they fix a DOI, correct a
year, reword a title, or retype the whole entry. So "is this the same source?"
has no exact answer, and the honest design records how confident the match is
rather than pretending it is certain.

The order below is strongest evidence first:

1. **DOI.** A normalised DOI is a durable identifier. If two entries share one,
   they are the same work.
2. **Title and year.** Titles are edited less often than the surrounding
   punctuation and author formatting, and a year narrows collisions between
   papers that share a common title.
3. **Title alone.** Weaker, because the year may have been the thing corrected.

Anything that matches by neither is reported as unmatched rather than guessed
at. An unmatched pair is not evidence of anything - it is a reference the system
could not follow across versions, and saying so is the point.
"""

import re
import unicodedata

# A title short enough to be a section heading ("Introduction", "Review") can
# collide across unrelated works, so title-based matching needs more to go on.
MIN_TITLE_WORDS_FOR_MATCH = 4

_PUNCTUATION = re.compile(r"[^\w\s]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")


def normalize_doi(doi: str | None) -> str | None:
    """Lowercase, stripped of any resolver prefix.

    Students paste DOIs in several shapes - bare, doi:, or a full
    https://doi.org/ URL - and all three name the same work.
    """
    if not doi:
        return None
    value = doi.strip().lower()
    # Strip any resolver prefix rather than listing them: enumerating literals
    # missed http://dx.doi.org/ on the first attempt, and the next variant would
    # have been missed too. A DOI always starts at "10.", so anything before it
    # is a resolver.
    marker = value.find("10.")
    if marker > 0:
        value = value[marker:]
    elif value.startswith("doi:"):
        value = value[len("doi:") :]
    value = value.strip().rstrip(".")
    return value or None


def normalize_title(title: str | None) -> str | None:
    """Case-folded, punctuation-stripped, whitespace-collapsed.

    Accents are folded too: the same title retyped from a PDF and from a
    database export often differs only in how its diacritics were encoded.
    """
    if not title:
        return None
    value = unicodedata.normalize("NFKD", title)
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = _PUNCTUATION.sub(" ", value.lower())
    value = _WHITESPACE.sub(" ", value).strip()
    return value or None


def _title_is_distinctive(normalized_title: str | None) -> bool:
    return bool(normalized_title) and len(normalized_title.split()) >= MIN_TITLE_WORDS_FOR_MATCH


def match_references(
    previous: list[dict],
    current: list[dict],
) -> tuple[list[tuple[dict, dict, str]], list[dict], list[dict]]:
    """Pair references from two versions.

    Returns (pairs, only_in_previous, only_in_current), where each pair carries
    the basis it was matched on - 'doi', 'title_and_year', or 'title' - so a
    caller can weigh a weak match differently from a certain one.

    Each reference is used at most once. Stronger bases are resolved first, so a
    DOI match is never lost to a title collision found earlier in the list.
    """
    unmatched_previous = list(previous)
    unmatched_current = list(current)
    pairs: list[tuple[dict, dict, str]] = []

    def _consume(matcher, basis: str) -> None:
        for old in list(unmatched_previous):
            for new in list(unmatched_current):
                if matcher(old, new):
                    pairs.append((old, new, basis))
                    unmatched_previous.remove(old)
                    unmatched_current.remove(new)
                    break

    def _by_doi(old: dict, new: dict) -> bool:
        old_doi = normalize_doi(old.get("doi"))
        return old_doi is not None and old_doi == normalize_doi(new.get("doi"))

    def _by_title_and_year(old: dict, new: dict) -> bool:
        old_title = normalize_title(old.get("title"))
        if not _title_is_distinctive(old_title):
            return False
        return (
            old_title == normalize_title(new.get("title"))
            and old.get("publication_year") is not None
            and old.get("publication_year") == new.get("publication_year")
        )

    def _by_title(old: dict, new: dict) -> bool:
        old_title = normalize_title(old.get("title"))
        if not _title_is_distinctive(old_title):
            return False
        return old_title == normalize_title(new.get("title"))

    _consume(_by_doi, "doi")
    _consume(_by_title_and_year, "title_and_year")
    _consume(_by_title, "title")

    return pairs, unmatched_previous, unmatched_current
