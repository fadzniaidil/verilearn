# Restore Docling in backend containers

Updated both backend Docker targets to install the existing `document-conversion` optional
dependency. A live grounded-claim test exposed that the running image could ingest paper
metadata but could not extract the legally downloaded open-access PDF, contradicting the
documented container behavior. Verification: rebuild the backend, ingest the paper content,
and confirm a completed immutable content version before claim analysis.
Also added the required `libxcb1` runtime package after the live conversion exposed a
missing `libxcb.so.1`, `libGL.so.1`, and `libgthread-2.0.so.0` dependencies
(`libxcb1`, `libgl1`, `libglib2.0-0`).
