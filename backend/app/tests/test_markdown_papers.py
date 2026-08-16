from app.services.second_brain.markdown_papers import get_markdown_paper, list_markdown_papers


def test_repository_second_brain_contains_all_imported_markdown_papers():
    papers = list_markdown_papers().items

    assert len(papers) == 132
    assert len({paper.id for paper in papers}) == 132
    assert any(paper.year == 2023 for paper in papers)
    assert any(paper.collection == "REF" for paper in papers)

    selected, content = get_markdown_paper(papers[0].id)
    assert selected.relative_path.endswith(".md")
    assert content.strip()

