# Admin AI provider setup

## Changed files

- `backend/app/db/migrations/023_ai_provider_settings.sql`
- `backend/app/core/config.py`
- `backend/app/schemas/admin.py`
- `backend/app/services/ai_settings.py`
- `backend/app/services/claims/ai_provider.py`
- `backend/app/services/claims/analysis.py`
- `backend/app/api/routes/admin.py`
- `backend/app/tests/test_claim_ai_provider.py`
- `frontend/src/api/admin.ts`
- `frontend/src/components/admin/AISettingsPanel.tsx`
- `frontend/src/pages/AdminPage.tsx`
- `docker-compose.yml`
- `ARCHITECTURE.md`, `docs/project-plan.md`, `MEMORY.md`

## What changed

Added admin-only configuration for OpenAI or Anthropic Claude, model selection, enablement,
encrypted API-key replacement, masked status, and connection testing. Keys use PostgreSQL
`pgcrypto` with `AI_SETTINGS_ENCRYPTION_KEY`; plaintext is never returned or audited. Claim
analysis now loads the selected provider while retaining deterministic fallback and HITL
escalation.

## Verification

- Focused backend AI tests pass.
- Frontend production build passes.
- The broader backend suite reached 98 passing tests but is non-green because the shared
  PostgreSQL integration fixture deadlocks with background document work and several new
  authentication/isolation tests fail outside the AI-setting paths.

## Remaining notes

- Set a strong `AI_SETTINGS_ENCRYPTION_KEY` before saving a key in Admin.
- Connection tests make a minimal provider request and may incur a very small API charge.
- OpenAI connection testing now performs a minimal Responses API inference, so a valid key
  with exhausted quota is reported as unavailable instead of passing a metadata-only check.
