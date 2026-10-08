from datetime import datetime

from pydantic import BaseModel

from app.schemas.analysis import ParsedDocumentDetail
from app.schemas.review import ExpertDecisionDetail
from app.schemas.scoring import RiskAssessmentDetail, RubricScoreDetail


class AuditEntry(BaseModel):
    action: str
    entity_type: str
    entity_id: str
    actor_user_id: str | None
    actor_name: str | None
    created_at: datetime


class PacketDecision(BaseModel):
    """A decision, with the version it actually judged.

    Decisions are submission-wide while the analysis in a packet is scoped to one
    version, so a decision made on v2 would otherwise appear under a v4 heading
    and read as though it judged the current draft. In an appeal that is exactly
    the ambiguity that matters, so each decision carries its own version.
    """

    decision: ExpertDecisionDetail
    thesis_version_number: int | None


class EvidencePacket(BaseModel):
    """Everything on record for one thesis version, in one readable document.

    This system produces evidence used in academic judgements, and academic
    judgements get appealed. When a student contests an outcome the institution
    needs the record in a form a person can read, not a database a developer has
    to query.

    It is an **export of stored records only**. Nothing here is recomputed: a
    packet that re-ran analysis would show a different answer from the one the
    decision was actually made on, which is precisely what it exists to prevent.
    Anything that was never recorded appears as null rather than being filled in.
    """

    submission_id: str
    title: str
    programme: str | None
    student_name: str
    supervisor_name: str | None
    thesis_version_id: str
    version_number: int
    uploaded_at: datetime
    generated_at: datetime

    parsed_document: ParsedDocumentDetail | None
    rubric_score: RubricScoreDetail | None
    risk_assessment: RiskAssessmentDetail | None
    decisions: list[PacketDecision]
    audit_trail: list[AuditEntry]
