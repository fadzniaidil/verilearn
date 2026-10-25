from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class VersionSummary(BaseModel):
    thesis_version_id: str
    version_number: int
    uploaded_at: datetime


class ReferenceChange(BaseModel):
    """One reference's fate between two versions.

    `match_basis` is how confidently the two entries were identified as the same
    source - 'doi' is certain, 'title' is weaker - so a reader can discount a
    weak match instead of treating every pairing as equally settled. None means
    the reference was not matched at all.
    """

    change: Literal[
        "resolved",
        "persisting",
        "newly_flagged",
        "unchanged_clear",
        "removed",
        "added_flagged",
        "added_clear",
    ]
    match_basis: Literal["doi", "title_and_year", "title"] | None
    reference_id: str | None
    previous_reference_id: str | None
    title: str | None
    raw_text: str
    previous_status: str | None
    current_status: str | None


class VersionComparison(BaseModel):
    """What a revision actually changed.

    `persisting_after_feedback_count` is the inattention signal: issues that were
    flagged, covered by feedback the student received, and are still flagged. It
    is a count for a supervisor to interpret, never a judgement - see the module
    docstring in services/versions/comparison.py.
    """

    submission_id: str
    current: VersionSummary | None
    previous: VersionSummary | None
    feedback_delivered_between: bool
    changes: list[ReferenceChange]
    resolved_count: int
    persisting_count: int
    new_count: int
    unmatched_count: int
    persisting_after_feedback_count: int
