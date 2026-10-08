# Review queue dates and ordering

## Changed files

- `frontend/src/components/DataTable.tsx`
- `frontend/src/components/ReviewQueueList.tsx`
- `backend/app/services/review/queue.py`

## What changed

The review queue now shows each case's submitted timestamp in a sortable column and defaults to newest first. The API also returns queue items newest first, so the default remains correct before the client applies its table sort.

## Verification

- Frontend build pending after this change.

## Notes

Reviewers can still select any column header to choose another order.
