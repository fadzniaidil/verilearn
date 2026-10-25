# Council review visibility

## Changed files

- `frontend/src/components/ReviewDetailPanel.tsx`

## What changed

The supervisor review detail now always renders its Council review section. When no deliberation exists for the selected submission, it explains why instead of disappearing.

## Verification

- Confirmed the local database contains four completed council deliberations for submission `b6e885b6-4690-464f-aaca-e56548a911d8` and none for the other seeded submission.
- Frontend build pending after this change.

## Notes

Council deliberations remain advisory and appear only after an unresolved, low-confidence, or likely fabricated automated source assessment.
