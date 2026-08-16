from pydantic import BaseModel, Field


class KnowledgeGraphNode(BaseModel):
    id: str
    node_type: str
    label: str
    status: str | None = None
    confidence: float | None = None
    requires_human_review: bool = False
    metadata: dict = Field(default_factory=dict)


class KnowledgeGraphEdge(BaseModel):
    source: str
    target: str
    relationship: str


class ThesisKnowledgeGraph(BaseModel):
    submission_id: str
    thesis_version_id: str
    title: str
    student_id: str
    student_name: str
    nodes: list[KnowledgeGraphNode]
    edges: list[KnowledgeGraphEdge]
    node_counts: dict[str, int]
    review_required_count: int
    notice: str = (
        "Automated relationships support academic review and are not final academic judgement."
    )

