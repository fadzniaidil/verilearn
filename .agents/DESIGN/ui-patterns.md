# UI Patterns

## Screen archetypes

| Archetype | Used by | Shape |
| --- | --- | --- |
| Submission workspace | Student | Upload, version list, per-version status, flagged issues, revision actions. |
| Review queue | Supervisor | Dense sortable list: student, version, risk band, score, age, priority. |
| Review detail | Supervisor | Evidence panel + decision controls in one column pair. |
| Evidence workspace / graph | Supervisor, examiner | Read-only claim - citation - reference - verification relationships. |
| Admin console | Admin | AI provider settings, navigation items, research-library curation. |

## Component patterns

- **RiskBadge** - the single source of risk presentation. Never hand-roll a risk color.
- **Metric** - one number with a label; used in dashboard summary rows.
- **PageIntro / WorkflowSteps** - orient the user in the six-stage learning cycle.
- **VerificationEvidenceSummary** - collapsed evidence per reference, expandable to raw
  source records including `source_db` provenance.
- **Decision controls** - approve / reject / revision required. Comment field is *required*
  for reject and revision-required; the control stays disabled until it is filled.

## Required states

Every data-backed panel implements four states explicitly:

- **Loading** - skeleton or inline spinner, never a blank region.
- **Empty** - says why it is empty (not yet analyzed, no references parsed, no assigned
  students) and what triggers content.
- **Error** - human-readable cause plus a retry affordance; never a raw stack or status code.
- **Success** - content with its version scope visible.

Conversion failures and unavailable paywalled sources are success-with-caveat, not errors:
they render as review-worthy items, not as broken UI.
