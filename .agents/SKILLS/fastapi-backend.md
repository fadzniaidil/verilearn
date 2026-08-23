# FastAPI Backend Skill Notes

## Skills

- `fastapi-python`
- `fastapi-expert`
- `fastapi-router-py`
- `fastapi`

## Source Repos

- `mindrally/skills`
- `jeffallan/claude-skills`
- `microsoft/agent-skills`
- `itechmeat/llm-code`

## Use For

- FastAPI app structure.
- API route handlers.
- Pydantic v2 request and response schemas.
- Dependency injection with `Depends()`.
- Async endpoint implementation.
- Service and repository layer boundaries.
- Raw SQL data-access boundaries.
- OpenAPI-friendly response models.
- HTTP status code correctness.
- Authentication and authorization patterns when the MVP requires them.

## VERILEARN Backend Guidance

- Build the backend inside `backend/`.
- Use Python 3.12.
- Use raw SQL for persistence; do not use SQLAlchemy or another ORM.
- Keep API routes under `/api/...`.
- Keep parsing, crawling, scoring, routing, and review as separate modules.
- Prefer Pydantic models over raw dictionaries for request and response contracts.
- Keep SQL in focused query/data-access modules and always use parameterized queries.
- Keep analysis output traceable to a specific `ThesisVersion`.
- Do not overwrite previous thesis versions or prior analysis records.
- Route medium-risk, high-risk, low-confidence, or conflicting cases to human review.

## Initial Route Families

- Submissions and thesis versions.
- Analysis start and analysis result retrieval.
- Reference verification results.
- Rubric scores and risk assessments.
- Review queue items.
- Expert decisions.
- Student feedback.
- Supervisor dashboard summaries.
