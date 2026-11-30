# 2026-11-30 — Untrack local-only files; demo video in README

## Changed files
- `.gitignore`: added `dblive-*.sql`, `nali/`, `scripts/`, `backups/`, `bootstrap/`.
- Removed from the Git index (local copies kept): `dblive-202608161422.sql`, `backups/` (1 SQL dump), `bootstrap/` (423-file UI template, unused by the app), `nali/` (5 NALI 2026 files), `scripts/vendor_graph_html.py`.
- `.env`, `.env.bak.*`, `NALI-thesis/`, `graphify-out/`, `brag-output/` were already ignored and untracked.
- `README.md`: Demo video section with a clickable thumbnail (`docs/screenshots/00-demo-thumbnail.png`, the video's title card) and a link near the top; dropped `scripts/` from the layout.

## Notes
- Untracking does not remove these files from Git history. The DB dumps stay in old commits until history is rewritten (e.g. `git filter-repo`) and force-pushed.
- The walkthrough video shows a pilot matric number (A22MJ0014) in the student workspace.
