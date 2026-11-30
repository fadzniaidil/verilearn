# NALI pilot student logins — 2026-10-25

- Enabled all 30 labelled development pilot student accounts with distinct generated passwords. Preserved the previously enabled A22MJ4005 password.
- Saved credentials in Git-ignored `NALI-thesis/pilot-student-credentials.csv` and `NALI-thesis/pilot-credentials.json`, both mode 600; updated the private pilot report note.
- Verified all 30 passwords against their stored hashes and sampled live API logins for the first, middle, and last accounts; each returned HTTP 200.
- No real student accounts or thesis source files were modified. These are local development identities only.
