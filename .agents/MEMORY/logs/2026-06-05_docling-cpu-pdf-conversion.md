# Docling CPU PDF Conversion

## Changed Files

- `backend/app/services/parsing/markdown_converter.py`
- `backend/README.md`
- `docs/project-plan.md`
- `MEMORY.md`

## Summary

- Fixed PDF Markdown conversion failures caused by Docling attempting CUDA execution on an incompatible local GPU/CUDA stack.
- Configured Docling PDF conversion with `PdfPipelineOptions(accelerator_options=AcceleratorOptions(device="cpu"))`.
- Kept Docling as the only document conversion engine for Markdown review copies.

## Verification

- Ran `uv run pytest` in `backend`: 25 passed, 1 warning.
- Ran `npm run build` in `frontend`: build passed.
- Ran direct conversion against `backend/storage/uploads/2327decd-1b6b-433f-944f-a1f85f4df375/v3/da4221df-c708-4a5c-bee5-ce27410033ee_update.pdf`: conversion completed with parser engine `docling`, source format `pdf`, and 32,540 characters of Markdown.

## Notes

- The reported failure was `CUDA error: no kernel image is available for execution on the device`.
- CPU conversion may be slower, but it is more reliable for local MVP workflows until the deployment GPU stack is validated.
