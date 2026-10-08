"""Evidence retrieval for claim and reference assessment.

A thin seam over the Obsidian research vault (`services/second_brain/vault.py`).
It exists so callers have one place to ask "what do we know about this?" without
knowing where the Second Brain lives.

This replaced a PostgreSQL-backed research library. The vault is now the single
source of truth, and its own CLI owns ingestion and auditing — VERILEARN only
reads.
"""

from app.services.second_brain.vault import retrieve_vault_evidence, vault_root

MAX_EXCERPTS = 3


def retrieve_ingested_evidence(claim_text: str, doi: str | None = None) -> list[dict]:
    """Return bounded, attributed excerpts supporting or contradicting `claim_text`.

    `doi` is the DOI of the reference the claim cites, when one was extracted. A
    DOI match against a vault note outranks lexical overlap, because finding the
    cited paper first is what a human reader would do.

    An empty list means no grounding was available. Callers must treat that as
    "not verified" rather than "nothing wrong" — an unsupported claim and an
    unexamined one are different findings. Use `grounding_available()` to tell
    those two apart.
    """
    return retrieve_vault_evidence(claim_text, doi)


def grounding_available() -> bool:
    """Whether a vault was attached to search at all.

    Retrieval returns an empty list for two different reasons, and since the
    relevance floor landed the second one is now common and is a *finding*:

    - no vault attached: nothing was looked at
    - vault attached, nothing cleared the relevance floor: we looked, and this
      corpus holds no evidence bearing on the claim

    Reporting both as a bare empty list would let "we could not check" pass as
    "we checked and found nothing", which is the failure this project keeps
    guarding against elsewhere.
    """
    return vault_root() is not None
