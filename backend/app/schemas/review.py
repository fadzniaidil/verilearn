from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.analysis import ParsedDocumentDetail
from app.schemas.email import rewrite_demo_email
from app.schemas.scoring import RiskAssessmentDetail, RubricScoreDetail
from app.schemas.claims import ClaimAnalysisRunDetail


class ReviewQueueSummary(BaseModel):
    id: str
    submission_id: str
    title: str
    student_name: str
    supervisor_name: str | None
    status: str
    priority: str
    risk_level: str
    confidence: float
    total_score: int
    reason: str
    created_at: datetime
    updated_at: datetime
    # How the supervisor reading this list relates to the item: 'main' if they
    # decide it, 'co' if they advise. None for an examiner, who is neither. The
    # screen uses it to withhold decision controls an adviser cannot use.
    viewer_role: Literal["main", "co"] | None = None


class ReviewQueueList(BaseModel):
    items: list[ReviewQueueSummary]


class ExpertDecisionDetail(BaseModel):
    id: str
    review_queue_item_id: str
    submission_id: str
    risk_assessment_id: str
    supervisor_id: str | None
    decision_type: str
    comments: str
    overrides_routing: bool
    created_at: datetime
    # Empty means no reference was individually judged in this decision. It does
    # not mean the supervisor agreed with the automated verdicts.
    reference_verdicts: list["ReferenceVerdictDetail"] = Field(default_factory=list)


class CheckCoverage(BaseModel):
    """Which automated checks actually ran on this draft.

    An unrun check must never read as a check that found nothing wrong. The
    database has always recorded this honestly; this carries it to the screen
    where the academic judgement is actually made.
    """

    reference_count: int
    crossref_checked: int
    unconfirmed_count: int
    # Unconfirmed references with no fabrication assessment, plus those whose
    # assessment could not run. From the reviewer's seat these are the same
    # thing: nobody checked whether the source exists.
    fabrication_check_missing_count: int
    # Three states, not a boolean. "The administrator turned this off" and "the
    # administrator turned it on and this host cannot run it" are different
    # problems with different owners, and a single `ready` flag told a supervisor
    # the same sentence for both.
    #
    #   ready        - enabled, and the CLI binary resolves on this host
    #   disabled     - switched off in admin settings; nothing is wrong
    #   unavailable  - switched on, but the binary is missing: a deployment fault
    ai_provider_state: Literal["ready", "disabled", "unavailable"]
    vault_attached: bool


class SecondBrainStagingDetail(BaseModel):
    """A paper a supervisor approved for the Second Brain, awaiting vault import."""

    id: str
    doi: str | None = None
    title: str
    status: Literal["staged", "imported", "rejected"]
    license: str | None = None
    created_at: datetime
    # The vault import step's hand-back (status, reason, paper_note, ...); a
    # `failed` result leaves status 'staged' because the vault will retry.
    import_result_json: dict | None = None
    ai_check_status: Literal["pending", "consistent", "uncertain", "mismatch", "unavailable"] = "pending"


class ReferenceCrawlRecommendationDetail(BaseModel):
    reference_id: str
    bibliography_index: int | None = None
    submitted_title: str | None = None
    submitted_raw_text: str | None = None
    source_db: str | None
    candidate_title: str | None
    candidate_doi: str | None
    candidate_authors: list[str] = Field(default_factory=list)
    candidate_year: int | None
    candidate_url: str | None
    match_confidence: float | None
    candidate_count_checked: int = 0
    best_candidate_title: str | None = None
    best_candidate_source: str | None = None
    best_match_confidence: float | None = None
    best_candidate_url: str | None = None
    best_candidate_year: int | None = None
    # {"year_match": bool | None, "author_match": bool | None}: why a close
    # title was still not accepted as the cited work.
    best_candidate_identity: dict | None = None
    candidate_full_text_url: str | None = None
    candidate_copy_kind: str | None = None
    candidate_copy_label: str | None = None
    # Crossref table-of-contents check of the cited journal issue; None when the
    # reference is not a journal citation with a page range. See
    # services/references/venue_check.py for the status values.
    venue_check: dict | None = None
    candidate_license: str | None = None
    # doi.org resolution of the DOI the student cited (any registry). See
    # `_resolve_cited_doi` in services/references/submission_crawler.py.
    doi_resolution: dict | None = None
    candidate_oa_status: str | None = None
    # Set once a supervisor has staged this candidate's PDF for the vault.
    second_brain_staging: SecondBrainStagingDetail | None = None
    status: Literal["candidate_found", "no_candidate_found"]
    created_at: datetime


class ReviewQueueDetail(BaseModel):
    item: ReviewQueueSummary
    parsed_document: ParsedDocumentDetail
    rubric_score: RubricScoreDetail
    risk_assessment: RiskAssessmentDetail
    decisions: list[ExpertDecisionDetail]
    claim_analysis: ClaimAnalysisRunDetail | None = None
    check_coverage: CheckCoverage | None = None
    crawl_recommendations: list[ReferenceCrawlRecommendationDetail] = Field(default_factory=list)
    # Advisory notes, oldest first. Separate from `decisions`: these carry no
    # academic authority.
    comments: list["ReviewCommentDetail"] = Field(default_factory=list)
    # THE_COUNCIL's readings of references the automated check could not settle.
    # Also advisory, and shown as such.
    council_deliberations: list["CouncilDeliberationDetail"] = Field(default_factory=list)


class ReferenceVerdictCreate(BaseModel):
    """A supervisor's judgement of one automated reference assertion.

    Optional per reference: a supervisor may record a submission decision without
    triaging a whole bibliography. Absence of a verdict is not agreement - it
    means no human confirmed that reference, and every metric built on these rows
    must treat it that way.
    """

    reference_id: str = Field(min_length=1, max_length=64)
    verdict: Literal["agree", "disagree", "unsure"]
    note: str | None = Field(default=None, max_length=2000)

    @field_validator("note")
    @classmethod
    def strip_blank_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class ReferenceVerdictDetail(BaseModel):
    id: str
    expert_decision_id: str
    reference_id: str
    reference_verification_id: str | None
    assessed_source: str | None
    assessed_status: str | None
    verdict: str
    note: str | None
    created_at: datetime


class ExpertDecisionCreate(BaseModel):
    decision_type: Literal["approve", "reject", "revision_required"]
    comments: str | None = Field(default=None, max_length=4000)
    supervisor_name: str | None = Field(default=None, max_length=160)
    supervisor_email: EmailStr | None = None
    reference_verdicts: list[ReferenceVerdictCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def reject_duplicate_reference_verdicts(self) -> "ExpertDecisionCreate":
        seen = [verdict.reference_id for verdict in self.reference_verdicts]
        if len(seen) != len(set(seen)):
            raise ValueError("Each reference may carry at most one verdict per decision.")
        return self

    @field_validator("supervisor_email", mode="before")
    @classmethod
    def rewrite_reserved_demo_domains(cls, value: object) -> object:
        return rewrite_demo_email(value)

    @model_validator(mode="after")
    def require_comments_for_flagged_decisions(self) -> "ExpertDecisionCreate":
        if self.comments is not None:
            self.comments = self.comments.strip() or None
        if self.decision_type in {"reject", "revision_required"} and not self.comments:
            raise ValueError("Comments are required for rejection or revision required decisions.")
        return self


class ReviewCommentCreate(BaseModel):
    """An advisory note from a supervisor on a queue item.

    No decision fields: a comment is deliberately not a lightweight decision.
    """

    body: str = Field(min_length=1, max_length=4000)

    @field_validator("body")
    @classmethod
    def require_non_blank_body(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("A comment cannot be blank.")
        return stripped


class ReviewCommentDetail(BaseModel):
    id: str
    review_queue_item_id: str
    submission_id: str
    author_user_id: str
    author_name: str
    # Frozen at write time - see services/review/comments.py.
    author_role: Literal["main", "co"]
    body: str
    created_at: datetime


class ReviewCommentList(BaseModel):
    review_queue_item_id: str
    comments: list[ReviewCommentDetail]


class CouncilMemberResponse(BaseModel):
    soul: str
    response: str


class CouncilDeliberationDetail(BaseModel):
    """One escalation to THE_COUNCIL, kept whole.

    Members are carried alongside the Chairman's synthesis rather than replaced
    by it: the disagreement is what justified escalating, and it is what a
    supervisor needs in order to judge whether the synthesis deserves their
    trust.
    """

    id: str
    reference_id: str | None
    subject: str
    question: str
    # Why one model could not settle it. Shown so escalation reads as a decision
    # someone can audit rather than something that mysteriously happened.
    escalation_reason: str
    provider: str
    model: str
    member_responses: list[CouncilMemberResponse] = Field(default_factory=list)
    chairman_verdict: str | None
    # complete - members spoke and the chairman synthesised
    # partial  - members spoke, nobody synthesised; the disagreement is unresolved
    # failed   - nothing could be obtained; recorded so the attempt is not invisible
    status: Literal["complete", "partial", "failed"]
    created_at: datetime
