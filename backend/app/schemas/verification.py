from pydantic import BaseModel, Field

from app.schemas.analysis import ParsedDocumentDetail, ReferenceVerificationDetail
from app.schemas.claims import ClaimAnalysisRunDetail
from app.schemas.scoring import ScoringResult


class HallucinationSummary(BaseModel):
    """Counts a student or supervisor can read at a glance.

    `flagged_*` are routing signals, not verdicts. Everything counted here is
    routed to a human; nothing in this payload rejects a submission.
    """

    references_total: int = 0
    references_confirmed: int = 0
    references_assessed_for_fabrication: int = 0
    references_likely_fabricated: int = 0
    references_indeterminate: int = 0
    claims_total: int = 0
    claims_requiring_review: int = 0
    claims_flagged_possible_hallucination: int = 0


class VerificationRunResult(BaseModel):
    submission_id: str
    parsed_document: ParsedDocumentDetail | None = None
    plausibility_assessments: list[ReferenceVerificationDetail] = Field(default_factory=list)
    claim_analysis: ClaimAnalysisRunDetail | None = None
    scoring: ScoringResult | None = None
    summary: HallucinationSummary = Field(default_factory=HallucinationSummary)
    #: Stage names that did not complete. A non-empty list means the result is partial.
    stages_failed: list[str] = Field(default_factory=list)
    #: Plain-language notes for the student, in the order the stages ran.
    notes: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
