# VERILEARN Second-Brain Paper Storage

Actual crawler papers ingested by an authenticated admin are stored here at runtime:

```text
papers/<research-library-paper-id>/v<version-number>/source.pdf
papers/<research-library-paper-id>/v<version-number>/extracted.md
```

Paper files and generated Markdown are intentionally ignored by Git because they may be large,
licensed, or sensitive. PostgreSQL stores immutable version metadata, SHA-256, parser
provenance, extraction status, and audit actor. The PDF remains the audit source; generated
Markdown is unreviewed until a human validates it.
