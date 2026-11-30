"""Bounded subprocess entry point for Docling PDF OCR."""

import sys
from pathlib import Path


def main() -> int:
    try:
        from docling.datamodel.accelerator_options import AcceleratorOptions
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
    except ModuleNotFoundError:
        return 42

    source, target = map(Path, sys.argv[1:3])
    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_options=PdfPipelineOptions(
                    accelerator_options=AcceleratorOptions(device="cpu"),
                )
            ),
        },
    )
    result = converter.convert(str(source))
    target.write_text(result.document.export_to_markdown(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
