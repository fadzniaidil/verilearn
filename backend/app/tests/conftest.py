"""Test-wide isolation from the developer's local environment.

Settings now load `.env` from the repository root, which is what `.env.example`
and ARCHITECTURE.md have always documented. That fixed a real bug - nothing read
that file before - but it also means a test run would otherwise inherit whatever
the developer happens to have configured locally.

That is not hypothetical: attaching a Second Brain vault immediately changed the
outcome of a claim-analysis test, because grounding found real evidence for a
claim the test expected to stay unsupported. A suite whose results depend on a
machine's `.env` is not a suite anyone can trust.

Anything environment-dependent is pinned here to a known value. Tests that want a
different value set it themselves - `test_claim_grounding.py` builds its own
fake vault, which stays the right pattern.
"""

import pytest

from app.core.config import settings


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pin developer-machine settings so tests describe the code, not the host."""
    # No vault unless a test attaches one. Grounding then reports itself
    # unavailable, which is the documented behaviour for a detached vault.
    monkeypatch.setattr(settings, "second_brain_vault_dir", "")
    # No automatic verification on upload. TestClient runs background tasks
    # inline once the response is sent, so leaving this on would make every
    # upload in the suite call the real Claude CLI - twenty seconds per test,
    # a different answer each run, and a hard dependency on the binary being
    # installed wherever the tests happen to run.
    #
    # `test_auto_verification.py` turns it back on deliberately, with the model
    # call stubbed.
    monkeypatch.setattr(settings, "auto_verify_on_upload", False)
