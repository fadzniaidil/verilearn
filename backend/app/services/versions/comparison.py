"""What changed between two versions of a thesis, and what did not.

This is the second half of the framework's stated purpose. The title promises
"AI Hallucination vs Student Inattention", and until now only the first half
existed: inattention appeared as one value in an optional per-claim LLM
assessment, and nothing compared one version to another.

Inattention is not a property of a document. It is a property of a *sequence* of
documents - the student was told about a problem and the next version still has
it. That is what separates it from hallucination, and it is the thing a
supervisor most wants to know before a viva.

**The operational definition used here:** a persisting issue is one that was
flagged on an earlier version, was covered by feedback the student received, and
is still flagged on the current version. Each of those three is a stored record,
so the signal is auditable rather than inferred by a model.

Two deliberate constraints:

- **Observation, never accusation.** `AGENTS.md` requires that feedback not imply
  the AI has final academic authority. "This reference was flagged in v2 and is
  unchanged in v3" is an observation a supervisor can interpret; "you ignored
  this" is a judgement the system is not entitled to make. Nothing in this module
  produces the latter, and `persisting_issue_count` is a count, not a verdict.
- **Nothing is stored.** Like `lib/submissionFlow.ts` on the frontend, this is
  derived on read from the version ledger, the analyses, and the feedback rows.
  A stored `inattention_score` column would be a second copy of a truth that
  already exists, free to drift from the records the audit trail is built on.
"""

from psycopg import Connection

from app.schemas.versions import (
    ReferenceChange,
    VersionComparison,
    VersionSummary,
)
from app.services.versions.matching import match_references

# Crossref outcomes that mean "a human should look at this". `verified` is the
# only status that closes a reference without review.
_UNRESOLVED_STATUSES = {"not_found", "uncertain", "conflict", "lookup_failed"}


def _is_flagged(reference: dict) -> bool:
    """Whether this reference was something the student was asked to deal with."""
    status = reference.get("verification_status")
    if status is None:
        return True
    if status in _UNRESOLVED_STATUSES:
        return True
    return bool(reference.get("verification_flags"))


def compare_submission_versions(connection: Connection, submission_id: str) -> VersionComparison:
    """Compare the two most recently analysed versions of a submission.

    Raises KeyError if the submission does not exist. A submission with fewer
    than two analysed versions returns a comparison with `previous` set to None
    rather than an error: having nothing to compare yet is a normal state, not a
    failure, and the caller should say so rather than showing an error.
    """
    submission = connection.execute(
        "SELECT id FROM submissions WHERE id = %s", (submission_id,)
    ).fetchone()
    if submission is None:
        raise KeyError(submission_id)

    versions = connection.execute(
        """
        SELECT tv.id AS thesis_version_id, tv.version_number, tv.uploaded_at,
               pd.id AS parsed_document_id
        FROM thesis_versions tv
        JOIN parsed_documents pd ON pd.thesis_version_id = tv.id
        WHERE tv.submission_id = %s AND pd.status <> 'failed'
        ORDER BY tv.version_number DESC, pd.created_at DESC
        """,
        (submission_id,),
    ).fetchall()

    # One parse per version: a version re-analysed twice must not look like two
    # versions to compare against each other.
    seen: set[int] = set()
    analysed = []
    for row in versions:
        if row["version_number"] in seen:
            continue
        seen.add(row["version_number"])
        analysed.append(row)

    if not analysed:
        return VersionComparison(
            submission_id=submission_id,
            current=None,
            previous=None,
            feedback_delivered_between=False,
            changes=[],
            resolved_count=0,
            persisting_count=0,
            new_count=0,
            unmatched_count=0,
            persisting_after_feedback_count=0,
        )

    current = analysed[0]
    previous = analysed[1] if len(analysed) > 1 else None

    current_summary = VersionSummary(
        thesis_version_id=current["thesis_version_id"],
        version_number=current["version_number"],
        uploaded_at=current["uploaded_at"],
    )
    if previous is None:
        return VersionComparison(
            submission_id=submission_id,
            current=current_summary,
            previous=None,
            feedback_delivered_between=False,
            changes=[],
            resolved_count=0,
            persisting_count=0,
            new_count=0,
            unmatched_count=0,
            persisting_after_feedback_count=0,
        )

    previous_refs = _references(connection, previous["parsed_document_id"])
    current_refs = _references(connection, current["parsed_document_id"])

    # Did the student actually receive feedback between these two uploads? A
    # problem the student was never told about is not inattention, however many
    # versions it survives.
    feedback_between = _feedback_delivered_between(
        connection,
        submission_id=submission_id,
        after=previous["uploaded_at"],
        before=current["uploaded_at"],
    )

    pairs, only_previous, only_current = match_references(previous_refs, current_refs)
    changes: list[ReferenceChange] = []

    for old, new, basis in pairs:
        was_flagged = _is_flagged(old)
        now_flagged = _is_flagged(new)
        if was_flagged and not now_flagged:
            change = "resolved"
        elif was_flagged and now_flagged:
            change = "persisting"
        elif not was_flagged and now_flagged:
            change = "newly_flagged"
        else:
            change = "unchanged_clear"
        changes.append(
            ReferenceChange(
                change=change,
                match_basis=basis,
                reference_id=new["id"],
                previous_reference_id=old["id"],
                title=new.get("title") or old.get("title"),
                raw_text=new["raw_text"],
                previous_status=old.get("verification_status"),
                current_status=new.get("verification_status"),
            )
        )

    for old in only_previous:
        # Present in the earlier version and not matched in this one. Removing a
        # source is a legitimate way to answer a flag, so this is reported as its
        # own outcome rather than counted as resolved or as still outstanding.
        changes.append(
            ReferenceChange(
                change="removed",
                match_basis=None,
                reference_id=None,
                previous_reference_id=old["id"],
                title=old.get("title"),
                raw_text=old["raw_text"],
                previous_status=old.get("verification_status"),
                current_status=None,
            )
        )

    for new in only_current:
        changes.append(
            ReferenceChange(
                change="added_flagged" if _is_flagged(new) else "added_clear",
                match_basis=None,
                reference_id=new["id"],
                previous_reference_id=None,
                title=new.get("title"),
                raw_text=new["raw_text"],
                previous_status=None,
                current_status=new.get("verification_status"),
            )
        )

    persisting = [change for change in changes if change.change == "persisting"]
    return VersionComparison(
        submission_id=submission_id,
        current=current_summary,
        previous=VersionSummary(
            thesis_version_id=previous["thesis_version_id"],
            version_number=previous["version_number"],
            uploaded_at=previous["uploaded_at"],
        ),
        feedback_delivered_between=feedback_between,
        changes=changes,
        resolved_count=sum(1 for change in changes if change.change == "resolved"),
        persisting_count=len(persisting),
        new_count=sum(
            1 for change in changes if change.change in {"newly_flagged", "added_flagged"}
        ),
        unmatched_count=sum(
            1 for change in changes if change.change in {"removed", "added_flagged", "added_clear"}
        ),
        # The inattention signal proper. Zero when no feedback reached the student
        # between the two uploads, however many issues persisted - they cannot
        # have ignored advice they were never given.
        persisting_after_feedback_count=len(persisting) if feedback_between else 0,
    )


def _references(connection: Connection, parsed_document_id: str) -> list[dict]:
    """References with their Crossref outcome.

    Filtered to `source = 'crossref'` deliberately: the AI plausibility row is a
    second opinion, and the question here is whether the issue the student was
    shown still stands.
    """
    return connection.execute(
        """
        SELECT
          dr.id,
          dr.raw_text,
          dr.title,
          dr.doi,
          dr.publication_year,
          rv.status AS verification_status,
          rv.uncertainty_flags AS verification_flags
        FROM document_references dr
        LEFT JOIN LATERAL (
          SELECT status, uncertainty_flags
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id AND rv.source = 'crossref'
          ORDER BY rv.created_at DESC, rv.id DESC
          LIMIT 1
        ) rv ON TRUE
        WHERE dr.parsed_document_id = %s
        ORDER BY dr.bibliography_index ASC
        """,
        (parsed_document_id,),
    ).fetchall()


def _feedback_delivered_between(
    connection: Connection, *, submission_id: str, after, before
) -> bool:
    row = connection.execute(
        """
        SELECT 1
        FROM student_feedback
        WHERE submission_id = %s AND created_at >= %s AND created_at <= %s
        LIMIT 1
        """,
        (submission_id, after, before),
    ).fetchone()
    return row is not None
