# AI provider status label

## Changed files

- `frontend/src/components/admin/AISettingsPanel.tsx`

## What changed

- The connection-test progress message now names the selected provider instead of always naming Claude Code.

## Verification

- Confirmed the installed `codex` command resolves and reports `codex-cli 0.155.1`.

## Notes

- macOS security currently blocks the `codex` executable when VERILEARN tries to run an AI check. The backend correctly reports this as exit status `-9`; resolving the local security warning requires user action in macOS.
