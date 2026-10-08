"""Tests for vault-backed evidence retrieval.

Grounding moved from a PostgreSQL research library to the Obsidian vault, which
another repository owns and another CLI writes. That makes two things worth
guarding: the vault is only ever read within its own root, and reference-list
paragraphs never masquerade as evidence — a bibliography shares nearly every term
with the claim citing it, so unfiltered it dominates retrieval.
"""

from pathlib import Path

import pytest

from app.services.second_brain import vault


@pytest.fixture()
def fake_vault(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "second-brain"
    papers = root / "vault" / "wiki" / "Papers"
    papers.mkdir(parents=True)
    source_dir = root / "paper_process" / "paper_md"
    source_dir.mkdir(parents=True)

    (source_dir / "alpha.md").write_text(
        "# Alpha\n\n"
        "Transfer learning raised malware classification accuracy to ninety-six percent "
        "on grayscale image representations of portable executable binaries.\n\n"
        "- He, Y., Lin, J., Liu, Z. Automl for model compression. ECCV, 2018.\n",
        encoding="utf-8",
    )
    (papers / "alpha.md").write_text(
        "---\n"
        'title: "Alpha: Transfer Learning for Malware"\n'
        "year: 2021\n"
        "authors:\n- \"Tan, A.\"\n"
        'doi: "10.1000/alpha"\n'
        'citation_key: "tan_2021"\n'
        "review_status: ai-generated\n"
        "evidence_strength: low\n"
        'source_md: "paper_process/paper_md/alpha.md"\n'
        "---\n\n# Summary\n\nStub.\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(vault.settings, "second_brain_vault_dir", str(root))
    vault.reload_vault()
    return root


def test_vault_reports_when_no_vault_is_attached(monkeypatch: pytest.MonkeyPatch) -> None:
    """A detached vault must be visible, not silently produce zero evidence."""
    monkeypatch.setattr(vault.settings, "second_brain_vault_dir", "")
    vault.reload_vault()
    assert vault.vault_root() is None
    assert vault.load_papers() == ()
    assert vault.vault_status()["attached"] is False


def test_paper_note_metadata_is_parsed(fake_vault: Path) -> None:
    papers = vault.load_papers()
    assert len(papers) == 1
    paper = papers[0]
    assert paper.title == "Alpha: Transfer Learning for Malware"
    assert paper.doi == "10.1000/alpha"
    assert paper.year == 2021
    assert paper.review_status == "ai-generated"
    assert paper.source_md_path is not None


def test_retrieval_returns_prose_and_carries_provenance(fake_vault: Path) -> None:
    results = vault.retrieve_vault_evidence(
        "malware classification accuracy using transfer learning on grayscale images"
    )
    assert results, "expected the source paragraph to match"
    top = results[0]
    assert "ninety-six percent" in top["excerpt"]
    # Provenance travels with the excerpt so a supervisor can weigh it.
    assert top["review_status"] == "ai-generated"
    assert top["evidence_strength"] == "low"
    assert top["doi"] == "10.1000/alpha"


def test_bibliography_paragraphs_are_never_returned_as_evidence(fake_vault: Path) -> None:
    results = vault.retrieve_vault_evidence("Automl for model compression He Lin Liu ECCV")
    assert all("Automl for model compression" not in item["excerpt"] for item in results)


def test_doi_match_outranks_lexical_overlap(fake_vault: Path) -> None:
    results = vault.retrieve_vault_evidence("transfer learning accuracy", doi="10.1000/alpha")
    assert results[0]["exact_reference_match"] is True


def test_source_paths_outside_the_vault_are_refused(fake_vault: Path, tmp_path: Path) -> None:
    """`source_md` is authored data, not a trusted path."""
    outside = tmp_path / "outside.md"
    outside.write_text("Secret content beyond the vault root.", encoding="utf-8")
    assert vault._safe_child(fake_vault, outside) is None
    assert vault._safe_child(fake_vault, fake_vault / "paper_process/paper_md/alpha.md") is not None


def test_bibliography_detection_covers_common_shapes() -> None:
    for line in (
        "[12] Smith, J. Deep learning. ICML, 2019.",
        "- He, Y., Lin, J. Automl for model compression. ECCV, 2018.",
        "See http://a.example/x and http://b.example/y for details of the corpus used.",
        "Work by Alpha (1999), Beta (2004), and Gamma (2011) established the baseline.",
    ):
        assert vault._is_bibliography_like(line) is True
    assert (
        vault._is_bibliography_like(
            "The model reached ninety-six percent accuracy on the malware image corpus."
        )
        is False
    )


# ---------------------------------------------------------------------------
# Relevance floor
# ---------------------------------------------------------------------------


def test_weak_lexical_matches_are_filtered_out(fake_vault, monkeypatch) -> None:
    """Returning the best of a bad set reads to a supervisor as evidence.

    Before the floor, retrieval returned its top three paragraphs however weak
    the overlap. Against an off-domain corpus that produced confident-looking
    "ingested evidence" panels of entirely unrelated papers - every excerpt in a
    real run scored between 0.167 and 0.5.
    """
    from app.core.config import settings
    from app.services.second_brain.vault import retrieve_vault_evidence

    monkeypatch.setattr(settings, "vault_min_relevance", 0.95)

    results = retrieve_vault_evidence("a claim sharing only incidental words", None)

    assert results == []


def test_an_exact_doi_match_bypasses_the_relevance_floor(fake_vault, monkeypatch) -> None:
    """A DOI match is an identity match, not a lexical guess.

    Finding the cited paper is what a human reader would do first, so a passage
    from it survives a floor that would reject the same overlap from any other
    paper.
    """
    from app.core.config import settings
    from app.services.second_brain.vault import retrieve_vault_evidence

    # High enough that lexical overlap alone could never clear it.
    monkeypatch.setattr(settings, "vault_min_relevance", 0.95)

    results = retrieve_vault_evidence("malware accuracy on binaries", "10.1000/alpha")

    assert results, "an exact DOI match must bypass the relevance floor"
    assert all(item["exact_reference_match"] for item in results)


def test_an_exact_doi_match_with_no_overlap_still_returns_nothing(
    fake_vault, monkeypatch
) -> None:
    """Identifying the cited paper is not the same as finding evidence in it.

    A deliberate boundary: when the claim shares no wording with any passage of
    the cited paper, the honest answer is that the paper is right and no passage
    bears on the claim. Surfacing an arbitrary paragraph because the DOI matched
    would be the same noise problem the floor exists to remove, just narrower.
    """
    from app.core.config import settings
    from app.services.second_brain.vault import retrieve_vault_evidence

    monkeypatch.setattr(settings, "vault_min_relevance", 0.0)

    results = retrieve_vault_evidence("zzz qqq xxx entirely unrelated wording", "10.1000/alpha")

    assert results == []


def test_grounding_available_distinguishes_detached_from_empty(monkeypatch) -> None:
    """"We could not look" and "we looked and found nothing" are different findings."""
    from app.core.config import settings
    from app.services.claims.grounding import grounding_available

    monkeypatch.setattr(settings, "second_brain_vault_dir", "")
    assert grounding_available() is False
