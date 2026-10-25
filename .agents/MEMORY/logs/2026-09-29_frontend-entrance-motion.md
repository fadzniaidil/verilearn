# 2026-09-29 — Frontend entrance motion

## Changed files
- `frontend/src/workspace.css`

## What changed
- Added `vl-rise` / `vl-fade` keyframes using the existing motion tokens
  (`--dur`, `--dur-settle`, `--ease`, `--ease-snap`).
- Page sections (`.main-content > *`) rise in with a stagger that stops at 160ms.
- Metric boxes, submission list items, version rows, feedback items and queue
  buttons rise in with a stagger that stops at 120ms. Data-table rows fade in.
- Queue buttons and submission list items lift 1px on hover (hover-capable
  devices only).
- The existing `prefers-reduced-motion` block still turns all of this off.

## Verification
- Not verified in the browser: the preview tool and Bash were unavailable
  (classifier errors, and another session holds port 5173).

## Notes
- Motion stays functional and short, per the design direction in `index.css`.
