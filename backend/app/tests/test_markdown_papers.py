from datetime import datetime, timezone

from app.schemas.research_library import MarkdownPaperSummary
from app.services.second_brain.markdown_papers import deduplicate, get_markdown_paper, list_markdown_papers


def _summary(relative_path: str, title: str, *, year: int | None = None, size_bytes: int = 1000):
    collection = relative_path.split("/")[0] if "/" in relative_path else "root"
    if year is None and collection.isdigit():
        year = int(collection)
    return MarkdownPaperSummary(
        id=relative_path,
        title=title,
        relative_path=relative_path,
        collection=collection,
        year=year,
        excerpt="excerpt",
        size_bytes=size_bytes,
        modified_at=datetime.now(tz=timezone.utc),
    )


LONG_TITLE = "A Compact Multi-Step Framework for Packing Identification in Portable Executable Files"


def test_repository_second_brain_lists_each_paper_once():
    papers = list_markdown_papers().items

    assert papers
    assert len({paper.id for paper in papers}) == len(papers)
    assert len({(paper.title.casefold(), paper.year) for paper in papers if len(paper.title.split()) >= 8}) == len(
        [paper for paper in papers if len(paper.title.split()) >= 8]
    )
    assert any(paper.year == 2023 for paper in papers)

    selected, content = get_markdown_paper(papers[0].id)
    assert selected.relative_path.endswith(".md")
    assert content.strip()


def test_identical_content_under_two_filenames_collapses_to_one_paper():
    kept, dropped = deduplicate(
        [
            (_summary("REF/file.md", "Review"), "hash-a"),
            (_summary("REF/file (1).md", "Review"), "hash-a"),
        ]
    )[0]

    assert kept.relative_path == "REF/file.md"
    assert [item.relative_path for item in dropped] == ["REF/file (1).md"]


def test_same_title_and_year_collapses_across_different_conversions():
    """The two converters produce different bytes, so only the title links them."""
    groups = deduplicate(
        [
            (_summary("2026/A Compact Multi-Step....md", LONG_TITLE, year=2026, size_bytes=70148), "hash-a"),
            (_summary("2026/A_Compact_Multi-Step_Identif.md", LONG_TITLE, year=2026, size_bytes=85315), "hash-b"),
        ]
    )

    assert len(groups) == 1
    kept, dropped = groups[0]
    assert kept.relative_path == "2026/A_Compact_Multi-Step_Identif.md"  # the larger, more complete conversion
    assert len(dropped) == 1


def test_shared_journal_banner_heading_does_not_merge_distinct_papers():
    groups = deduplicate(
        [
            (_summary("REF/paper-one.md", "Computers &amp; Security"), "hash-a"),
            (_summary("REF/paper-two.md", "Computers &amp; Security"), "hash-b"),
        ]
    )

    assert len(groups) == 2


def test_same_title_in_different_years_stays_separate():
    groups = deduplicate(
        [
            (_summary("2024/paper.md", LONG_TITLE, year=2024), "hash-a"),
            (_summary("2025/paper.md", LONG_TITLE, year=2025), "hash-b"),
        ]
    )

    assert len(groups) == 2


def test_a_record_matching_two_groups_merges_them():
    groups = deduplicate(
        [
            (_summary("REF/by-hash.md", "Short banner"), "hash-a"),
            (_summary("2026/by-title.md", LONG_TITLE, year=2026), "hash-b"),
            (_summary("2026/bridge.md", LONG_TITLE, year=2026), "hash-a"),
        ]
    )

    assert len(groups) == 1
    assert len(groups[0][1]) == 2


def test_a_year_collection_is_preferred_over_the_reference_dump():
    kept, _ = deduplicate(
        [
            (_summary("REF/paper.md", "Review", size_bytes=99999), "hash-a"),
            (_summary("2024/paper.md", "Review", size_bytes=100), "hash-a"),
        ]
    )[0]

    assert kept.relative_path == "2024/paper.md"
