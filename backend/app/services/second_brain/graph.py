from collections import Counter

from psycopg import Connection

from app.services.second_brain.vault import load_papers as load_vault_papers
from app.services.second_brain.vault import normalize_doi as normalize_vault_doi

from app.schemas.second_brain import (
    KnowledgeGraphEdge,
    KnowledgeGraphNode,
    ThesisKnowledgeGraph,
)



def _append_verification(
    nodes: list,
    edges: list,
    row: dict,
    reference_id: str,
    verification_review: bool,
) -> None:
    """One verification node per source, labelled with the source it came from."""
    if not row["verification_id"]:
        return
    verification_id = f"verification:{row['verification_id']}"
    nodes.append(
        KnowledgeGraphNode(
            id=verification_id,
            node_type="verification",
            label=f"{row['verification_source']}: {row['verification_status']}",
            status=row["verification_status"],
            confidence=row["verification_confidence"],
            requires_human_review=verification_review or bool(row["verification_flags"]),
            metadata={
                "explanation": row["match_explanation"],
                "uncertainty_flags": row["verification_flags"] or [],
                "source": row["verification_source"],
            },
        )
    )
    edges.append(
        KnowledgeGraphEdge(
            source=reference_id,
            target=verification_id,
            relationship="checked_by",
        )
    )


def get_thesis_knowledge_graph(
    connection: Connection,
    submission_id: str,
) -> ThesisKnowledgeGraph:
    """Derive a read-only graph from the latest analysis of the current thesis version."""
    context = connection.execute(
        """
        SELECT
          s.id AS submission_id,
          s.title,
          s.student_id,
          student.name AS student_name,
          tv.id AS thesis_version_id,
          tv.version_number,
          tv.original_filename,
          pd.id AS parsed_document_id
        FROM submissions s
        JOIN users student ON student.id = s.student_id
        JOIN thesis_versions tv ON tv.id = s.current_version_id
        JOIN parsed_documents pd ON pd.thesis_version_id = tv.id
        WHERE s.id = %s AND pd.status <> 'failed'
        ORDER BY pd.created_at DESC
        LIMIT 1
        """,
        (submission_id,),
    ).fetchone()
    if context is None:
        raise KeyError(submission_id)

    run = connection.execute(
        """
        SELECT id
        FROM claim_analysis_runs
        WHERE parsed_document_id = %s
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (context["parsed_document_id"],),
    ).fetchone()
    run_id = run["id"] if run else None

    nodes = [
        KnowledgeGraphNode(
            id=f"submission:{context['submission_id']}",
            node_type="thesis",
            label=context["title"],
            metadata={"student_name": context["student_name"]},
        ),
        KnowledgeGraphNode(
            id=f"version:{context['thesis_version_id']}",
            node_type="version",
            label=f"Version {context['version_number']}",
            metadata={"original_filename": context["original_filename"]},
        ),
    ]
    edges = [
        KnowledgeGraphEdge(
            source=f"submission:{context['submission_id']}",
            target=f"version:{context['thesis_version_id']}",
            relationship="has_version",
        )
    ]

    citation_rows = connection.execute(
        """
        SELECT id, raw_text, context_text, paragraph_index, extraction_confidence,
               uncertainty_flags
        FROM citations
        WHERE parsed_document_id = %s
        ORDER BY paragraph_index, character_start NULLS LAST, id
        """,
        (context["parsed_document_id"],),
    ).fetchall()
    for row in citation_rows:
        node_id = f"citation:{row['id']}"
        nodes.append(
            KnowledgeGraphNode(
                id=node_id,
                node_type="citation",
                label=row["raw_text"],
                confidence=row["extraction_confidence"],
                requires_human_review=bool(row["uncertainty_flags"]),
                metadata={
                    "context_text": row["context_text"],
                    "paragraph_index": row["paragraph_index"],
                    "uncertainty_flags": row["uncertainty_flags"],
                },
            )
        )

    reference_rows = connection.execute(
        """
        SELECT
          dr.id, dr.title, dr.raw_text, dr.authors_text, dr.publication_year, dr.doi,
          dr.extraction_confidence, dr.uncertainty_flags,
          rv.id AS verification_id, rv.status AS verification_status,
          rv.confidence AS verification_confidence, rv.source AS verification_source,
          rv.match_explanation, rv.uncertainty_flags AS verification_flags
        FROM document_references dr
        LEFT JOIN LATERAL (
          -- One row per source, not "the latest row". Crossref and the
          -- fabrication check answer different questions and are written in the
          -- same transaction with an identical created_at, so picking the
          -- newest returned an arbitrary one of the two and the graph could
          -- describe the same thesis differently on consecutive reads.
          --
          -- The node label already names its source, so both belong in the
          -- graph: dropping one would hide evidence the reviewer is entitled
          -- to, and this layer never guesses at missing links.
          SELECT DISTINCT ON (source) id, status, confidence, source,
                 match_explanation, uncertainty_flags
          FROM reference_verifications
          WHERE reference_id = dr.id
          ORDER BY source, created_at DESC, id DESC
        ) rv ON TRUE
        WHERE dr.parsed_document_id = %s
        ORDER BY dr.bibliography_index, dr.id, rv.source
        """,
        (context["parsed_document_id"],),
    ).fetchall()
    # One row per (reference, verification source), so a reference with both a
    # Crossref result and a fabrication assessment arrives twice. Emit its
    # reference node once and a verification node per source.
    emitted_references: set[str] = set()
    for row in reference_rows:
        reference_id = f"reference:{row['id']}"
        # A reference needs review unless CROSSREF verified it with confidence.
        # Deriving this from whichever row happened to arrive would make the flag
        # depend on the fabrication check having run, which is unrelated to
        # whether the source is indexed.
        verification_review = row["verification_source"] != "crossref" or (
            row["verification_status"] != "verified"
            or row["verification_confidence"] is None
            or row["verification_confidence"] < 0.82
        )
        if reference_id in emitted_references:
            _append_verification(nodes, edges, row, reference_id, verification_review)
            continue
        emitted_references.add(reference_id)
        nodes.append(
            KnowledgeGraphNode(
                id=reference_id,
                node_type="reference",
                label=row["title"] or row["raw_text"],
                confidence=row["extraction_confidence"],
                requires_human_review=bool(row["uncertainty_flags"]) or verification_review,
                metadata={
                    "authors_text": row["authors_text"],
                    "publication_year": row["publication_year"],
                    "doi": row["doi"],
                    "raw_text": row["raw_text"],
                },
            )
        )
        edges.append(
            KnowledgeGraphEdge(
                source=f"version:{context['thesis_version_id']}",
                target=reference_id,
                relationship="lists_reference",
            )
        )
        _append_verification(nodes, edges, row, reference_id, verification_review)

    # Second Brain papers come from the Obsidian vault, matched to a reference by
    # DOI. The vault replaced a database research library; VERILEARN reads it and
    # never writes it, so there is no ingestion state to reconcile here — only
    # whether a human has reviewed the note, which the graph surfaces honestly.
    reference_rows = connection.execute(
        """
        SELECT id, doi
        FROM document_references
        WHERE parsed_document_id = %s AND doi IS NOT NULL
        ORDER BY bibliography_index
        """,
        (context["parsed_document_id"],),
    ).fetchall()
    papers_by_doi = {paper.doi: paper for paper in load_vault_papers() if paper.doi}
    added_library_nodes: set[str] = set()
    for row in reference_rows:
        paper = papers_by_doi.get(normalize_vault_doi(row["doi"]))
        if paper is None:
            continue
        library_id = f"research_paper:{paper.note_id}"
        # A note nobody has checked is not settled evidence, and the graph says so.
        requires_review = paper.review_status in {"ai-generated", "unknown"}
        if library_id not in added_library_nodes:
            nodes.append(
                KnowledgeGraphNode(
                    id=library_id,
                    node_type="research_paper",
                    label=paper.title,
                    status=paper.review_status,
                    confidence=None,
                    requires_human_review=requires_review,
                    metadata={
                        "doi": paper.doi,
                        "authors": list(paper.authors),
                        "publication_year": paper.year,
                        "citation_key": paper.citation_key,
                        "evidence_strength": paper.evidence_strength,
                        "source": "second_brain_vault",
                        "link_provenance": "exact normalized DOI",
                    },
                )
            )
            added_library_nodes.add(library_id)
        edges.append(
            KnowledgeGraphEdge(
                source=f"reference:{row['id']}",
                target=library_id,
                relationship="matches_library_paper_by_doi",
            )
        )

    if run_id:
        claim_rows = connection.execute(
            """
            SELECT
              c.id, c.claim_text, c.claim_type, c.paragraph_index,
              c.extraction_confidence, c.logical_consistency_status,
              c.argument_strength, c.uncertainty_flags AS claim_flags,
              cer.citation_id, cer.reference_id, cer.support_status,
              cer.factuality_status, cer.alignment_score, cer.explanation,
              cer.uncertainty_flags AS evidence_flags
            FROM claims c
            JOIN claim_evidence_results cer ON cer.claim_id = c.id
            WHERE c.claim_analysis_run_id = %s
            ORDER BY c.paragraph_index, c.sentence_index, cer.created_at
            """,
            (run_id,),
        ).fetchall()
        for row in claim_rows:
            claim_id = f"claim:{row['id']}"
            flags = list(dict.fromkeys([*(row["claim_flags"] or []), *(row["evidence_flags"] or [])]))
            requires_review = (
                row["support_status"] != "supported"
                or row["factuality_status"] != "corroborated"
                or row["logical_consistency_status"] == "possible_conflict"
                or bool(flags)
            )
            nodes.append(
                KnowledgeGraphNode(
                    id=claim_id,
                    node_type="claim",
                    label=row["claim_text"],
                    status=row["support_status"],
                    confidence=row["extraction_confidence"],
                    requires_human_review=requires_review,
                    metadata={
                        "claim_type": row["claim_type"],
                        "paragraph_index": row["paragraph_index"],
                        "factuality_status": row["factuality_status"],
                        "alignment_score": row["alignment_score"],
                        "argument_strength": row["argument_strength"],
                        "explanation": row["explanation"],
                        "uncertainty_flags": flags,
                    },
                )
            )
            edges.append(
                KnowledgeGraphEdge(
                    source=f"version:{context['thesis_version_id']}",
                    target=claim_id,
                    relationship="contains_claim",
                )
            )
            if row["citation_id"]:
                edges.append(
                    KnowledgeGraphEdge(
                        source=claim_id,
                        target=f"citation:{row['citation_id']}",
                        relationship="supported_by_citation",
                    )
                )
            if row["citation_id"] and row["reference_id"]:
                edges.append(
                    KnowledgeGraphEdge(
                        source=f"citation:{row['citation_id']}",
                        target=f"reference:{row['reference_id']}",
                        relationship="resolves_to_reference",
                    )
                )

    counts = Counter(node.node_type for node in nodes)
    return ThesisKnowledgeGraph(
        submission_id=context["submission_id"],
        thesis_version_id=context["thesis_version_id"],
        title=context["title"],
        student_id=context["student_id"],
        student_name=context["student_name"],
        nodes=nodes,
        edges=edges,
        node_counts=dict(counts),
        review_required_count=sum(node.requires_human_review for node in nodes),
    )
