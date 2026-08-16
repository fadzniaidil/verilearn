from pathlib import Path

from app.services.claims import grounding


def test_terms_and_paragraphs_support_bounded_lexical_retrieval() -> None:
    paragraphs = grounding._paragraphs(
        "# Paper\n\nThe intervention improved citation accuracy by twenty percent in supervised trials.\n\nShort."
    )
    assert len(paragraphs) == 1
    assert "citation" in grounding._terms(paragraphs[0])


def test_safe_markdown_rejects_content_outside_library(tmp_path: Path, monkeypatch) -> None:
    library = tmp_path / "library"
    library.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("Evidence outside the controlled research library.", encoding="utf-8")
    monkeypatch.setattr(grounding.settings, "second_brain_storage_dir", library)
    assert grounding._read_safe_markdown(str(outside)) is None
