"""Which automated checks actually ran on this draft.

`ARCHITECTURE.md` states the failure mode plainly: with no AI provider
configured, the fabrication check "is skipped silently, so a deployment can
believe references were checked when they were not". The data has always been
honest about it — a plausibility run that fails records `indeterminate` with an
`ai_plausibility_unavailable` flag — but the review screen showed no sign.

The system's core safety property is that an unrun check stays visible rather
than passing as clean. That property held in the database and was easy to miss
in the interface, and the supervisor is precisely the person who must not be
misled. This computes it per submission so it can be said out loud.

Nothing here is stored: it is counted from the verification rows on read.
"""

from psycopg import Connection

from app.schemas.review import CheckCoverage
from app.services.ai_cli import cli_binary_available
from app.services.ai_settings import load_runtime_ai_config
from app.services.second_brain.vault import vault_status


def get_check_coverage(connection: Connection, parsed_document_id: str) -> CheckCoverage:
    row = connection.execute(
        """
        SELECT
          COUNT(*) AS reference_count,
          COUNT(*) FILTER (WHERE crossref.id IS NOT NULL) AS crossref_checked,
          COUNT(*) FILTER (
            WHERE crossref.status IS NOT NULL AND crossref.status <> 'verified'
          ) AS unconfirmed,
          COUNT(*) FILTER (
            WHERE crossref.status IS NOT NULL AND crossref.status <> 'verified'
              AND ai.id IS NULL
          ) AS unconfirmed_never_assessed,
          COUNT(*) FILTER (
            WHERE ai.uncertainty_flags @> '["ai_plausibility_unavailable"]'::jsonb
          ) AS assessment_failed
        FROM document_references dr
        LEFT JOIN LATERAL (
          SELECT id, status
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id AND rv.source = 'crossref'
          ORDER BY rv.created_at DESC, rv.id DESC
          LIMIT 1
        ) crossref ON TRUE
        LEFT JOIN LATERAL (
          SELECT id, uncertainty_flags
          FROM reference_verifications rv
          WHERE rv.reference_id = dr.id AND rv.source = 'ai_plausibility'
          ORDER BY rv.created_at DESC, rv.id DESC
          LIMIT 1
        ) ai ON TRUE
        WHERE dr.parsed_document_id = %s
        """,
        (parsed_document_id,),
    ).fetchone()

    config = load_runtime_ai_config(connection)
    vault = vault_status()

    # Separate the administrator's choice from the host's capability. Reporting
    # one boolean told a supervisor "not configured on this host" whether the
    # check had been switched off deliberately or the deployment was broken -
    # different problems, different owners, and only one of them is a fault.
    if not config.enabled:
        provider_state = "disabled"
    elif not cli_binary_available():
        provider_state = "unavailable"
    else:
        provider_state = "ready"

    # An unconfirmed reference with no assessment row at all, and one whose
    # assessment could not run, are the same thing from the reviewer's seat:
    # nobody checked whether the source exists.
    unchecked = (row["unconfirmed_never_assessed"] or 0) + (row["assessment_failed"] or 0)

    return CheckCoverage(
        reference_count=row["reference_count"] or 0,
        crossref_checked=row["crossref_checked"] or 0,
        unconfirmed_count=row["unconfirmed"] or 0,
        fabrication_check_missing_count=unchecked,
        ai_provider_state=provider_state,
        vault_attached=bool(vault["attached"]),
    )
