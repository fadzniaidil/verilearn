# Login page redesign

## Changed files

- `frontend/src/pages/LoginPage.tsx`
- `frontend/src/index.css`

## What changed

- Rebuilt the sign-in page as a dedicated VERILEARN authentication workspace with a product masthead, verification-cycle panel, role selection, and credentials form.
- Added brief entrance motion, selected-role feedback, and a slow drift on the single large brand gradient accent.
- Respects the existing global reduced-motion preference.

## Verification

- `npm run build` and `npm run lint` in `frontend/`.
- Reviewed the login page in the local browser.
