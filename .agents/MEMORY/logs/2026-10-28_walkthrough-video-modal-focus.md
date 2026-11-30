# Walkthrough video and modal focus fix — 2026-10-28

## Changed files
- `docs/demo/record-walkthrough.mjs` (new): Playwright script that records the student → supervisor → student cycle with an in-page cursor, click ripples, captions, and title/part/outro cards. Reads pilot credentials from the Git-ignored `NALI-thesis/pilot-credentials.json`; never prints them.
- `docs/demo/build-video.sh` (new): ffmpeg pass — 6x speed-up of the AI-verification wait, 1920x1080 lanczos upscale, H.264.
- `docs/demo/demo-thesis.md` (new): synthetic thesis with five real DOIs/papers and one invented reference (Hamid & Rahman, 2024) so the check has something to flag.
- `docs/demo/verilearn-walkthrough.mp4` (new): 2:57 final video, 25 MB.
- `frontend/src/components/Modal.tsx`: bug fix. The open effect depended on `onClose`, which callers pass as an inline arrow, so every keystroke re-ran it and moved focus to the first control (the Esc close button); the next space closed the dialog. `onClose` is now read through a ref and the effect keys on `open` only.

## Verification
- `npx eslint src/components/Modal.tsx` and `tsc -p tsconfig.app.json --noEmit` pass.
- Playwright: typing a full title into the New submission dialog now keeps it open (previously closed).
- Full recording ran end to end; contact sheets reviewed for every stage.

## Notes / risks
- The screenstudio-alt skill folder ships only SKILL.md (no render.py/polish.py), so polish was done in-page plus ffmpeg instead.
- Recording created dev-DB records: demo submissions for pilot students A22MJ0011 (rehearsal) and A22MJ0014 (final take, with a revision_required decision by the NALI development supervisor).
- Playwright is not a frontend dependency; it was installed in a scratch directory to run the script.
- The 25 MB MP4 sits in `docs/demo/`; consider Git LFS or excluding it before committing.
