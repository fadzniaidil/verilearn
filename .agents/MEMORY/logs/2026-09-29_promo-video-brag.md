# 2026-09-29 — VERILEARN promotional video (/brag + Hyperframes)

## Changed files
- `brag-output/` (new, gitignored): `brag-plan.md`, `composition-brief.md`, `composition/index.html`,
  `composition/assets/{fonts,music,sfx,vo}`, `share-copy.txt`, `brag.mp4`, `brag.jpg`, `work/`.
- `.gitignore`: added `brag-output*/`.

## What changed
- ~4:48 narrated promo (1920x1080, 30fps) following one fabricated citation through the six-stage
  AI Learning Cycle: cold open, reveal, cycle, submission, verification, rubric/routing, supervisor review,
  revision, close.
- Narration: Kokoro `am_michael` via `npx hyperframes tts` (9 clips, ~3:13). Music: three bundled tracks
  crossfaded and sidechain-ducked under the VO with ffmpeg.
- UI is recreated in HTML using the workspace.css palette; all student IDs, DOIs and dates are fictional.

## Verification
- `npx hyperframes check`: 0 errors, contrast 75/75 AA, 0 layout issues (warnings: monolithic-file advisory,
  short SFX slot lengths).
- Snapshot contact sheets reviewed for every scene.

## Notes / risks
- Kokoro TTS needed a scratch venv (`kokoro-onnx`, `soundfile`) and espeak data files symlinked into the
  `espeakng_loader` package dir; set `HYPERFRAMES_PYTHON` to that venv.
- Georgia font copied from macOS system fonts for local rendering only — do not redistribute the composition folder.
- Claim-evidence panel shows a "partially supported" verdict; the real feature is still deterministic + optional LLM,
  so keep marketing copy at "flags", not "detects all hallucinations".
