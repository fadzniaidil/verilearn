import json

import pytest

from app.services.claims import ai_provider
from app.services.ai_settings import RuntimeAIConfig


class _Response:
    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"output_text": json.dumps({"assessments": [{
            "item_index": 0, "support_status": "unverified", "confidence": 0.65,
            "failure_mode": "uncertain", "explanation": "No abstract was supplied.",
            "requires_human_review": True, "evidence_ids": [],
        }]})}


class _Client:
    def __init__(self, **kwargs) -> None:
        self.request = None

    def __enter__(self):
        return self

    def __exit__(self, *args) -> None:
        return None

    def post(self, url, **kwargs):
        self.request = kwargs
        assert kwargs["json"]["store"] is False
        assert "full thesis" not in json.dumps(kwargs["json"]).lower()
        return _Response()


def test_provider_uses_structured_output_and_minimal_evidence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_provider.httpx, "Client", _Client)

    results = ai_provider.assess_claim_evidence([{
        "item_index": 0, "claim": "Accuracy improved by 20%.",
        "citation": "(Smith, 2024)", "reference": "Smith (2024). Study.",
        "verification_status": "verified", "verification_confidence": 0.9,
    }], RuntimeAIConfig("openai", "gpt-5-mini", "test-key", True))

    assert results[0].support_status == "unverified"
    assert results[0].requires_human_review is True


def test_provider_is_disabled_without_explicit_enablement(monkeypatch: pytest.MonkeyPatch) -> None:
    assert ai_provider.assess_claim_evidence(
        [{"item_index": 0}], RuntimeAIConfig("openai", "gpt-5-mini", "test-key", False)
    ) == []


class _ClaudeResponse(_Response):
    def json(self) -> dict:
        return {"content": [{"type": "tool_use", "input": {"assessments": [{
            "item_index": 0, "support_status": "unverified", "confidence": 0.7,
            "failure_mode": "uncertain", "explanation": "Source text is unavailable.",
            "requires_human_review": True, "evidence_ids": [],
        }]}}]}


class _ClaudeClient(_Client):
    def post(self, url, **kwargs):
        assert url == "https://api.anthropic.com/v1/messages"
        assert kwargs["headers"]["x-api-key"] == "claude-key"
        assert kwargs["json"]["tool_choice"]["name"] == "record_claim_assessments"
        return _ClaudeResponse()


def test_anthropic_provider_uses_forced_structured_tool(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_provider.httpx, "Client", _ClaudeClient)
    results = ai_provider.assess_claim_evidence(
        [{"item_index": 0, "claim": "A claim"}],
        RuntimeAIConfig("anthropic", "claude-sonnet", "claude-key", True),
    )
    assert results[0].failure_mode == "uncertain"


class _OllamaResponse(_Response):
    def json(self) -> dict:
        return {"message": {"content": json.dumps({"assessments": [{
            "item_index": 0, "support_status": "supported", "confidence": 0.91,
            "failure_mode": "none", "explanation": "The supplied excerpt supports the claim.",
            "requires_human_review": False, "evidence_ids": ["paper-1:excerpt-2"],
        }]})}}


class _OllamaClient(_Client):
    def post(self, url, **kwargs):
        assert url == "https://ollama.com/api/chat"
        assert kwargs["headers"]["Authorization"] == "Bearer ollama-key"
        assert kwargs["json"]["stream"] is False
        assert kwargs["json"]["format"]["type"] == "object"
        return _OllamaResponse()


def test_ollama_cloud_provider_uses_authenticated_structured_chat(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_provider.httpx, "Client", _OllamaClient)
    results = ai_provider.assess_claim_evidence(
        [{"item_index": 0, "claim": "A grounded claim", "evidence": [{"evidence_id": "paper-1:excerpt-2"}]}],
        RuntimeAIConfig("ollama", "gpt-oss:120b", "ollama-key", True, "https://ollama.com"),
    )
    assert results[0].support_status == "supported"
    assert results[0].evidence_ids == ["paper-1:excerpt-2"]
