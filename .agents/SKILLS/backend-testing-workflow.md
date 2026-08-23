# Backend Testing and Workflow Skill Notes

## Skills

- `test-driven-development`
- `verification-before-completion`
- `backend-testing`
- `systematic-debugging`
- `writing-plans`
- `executing-plans`

## Source Repos

- `obra/superpowers`
- `supercent-io/skills-template`

## Use For

- TDD loops for backend behavior.
- FastAPI and Pytest test patterns.
- Final verification before completion.
- Hypothesis-driven debugging.
- Step-by-step implementation of larger backend milestones.

## Critical Backend Test Areas

- Low-risk, high-confidence auto-approval.
- Low-risk, low-confidence routing to human review.
- Medium-risk routing to human review.
- High-risk priority routing to human review.
- Conflicting crawler/model/rubric signals routing to human review.
- Expert decision persistence.
- Thesis version history preservation.
- Audit event creation.
- Reference verification cache behavior.
- Raw SQL query behavior and parameterization.
- API response models and status codes.

## VERILEARN Verification Rule

Backend work is not complete until the relevant tests or manual checks prove:

- Risk routing follows the project rules.
- Human review is preserved for uncertain cases.
- Stored data remains traceable.
- Prior thesis versions and analysis records are not overwritten.
