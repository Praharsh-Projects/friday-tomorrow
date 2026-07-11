from __future__ import annotations

from dataclasses import dataclass

import httpx
from pydantic import BaseModel

from app.ai_providers import AIProviderChain, redact_sensitive_data


class Suggestion(BaseModel):
    category_id: str
    summary: str
    confidence: float


@dataclass
class ProviderSettings:
    ai_provider_order: str = "ollama,google,fallback"
    ai_timeout_seconds: float = 1
    ollama_base_url: str = "http://ollama.test"
    ollama_model: str = "gemma4:12b"
    google_gemma_api_key: str | None = None
    google_gemma_model: str = "gemma-4-26b-a4b-it"

    @property
    def effective_google_gemma_api_key(self) -> str | None:
        return self.google_gemma_api_key


def _fallback() -> Suggestion:
    return Suggestion(category_id="other", summary="Fallback", confidence=0.4)


def test_ollama_structured_output_is_validated() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("http://ollama.test/api/chat")
        body = request.read().decode()
        assert "gemma4:12b" in body
        assert '"format"' in body
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": (
                        '{"category_id":"documents","summary":"Find terms",'
                        '"confidence":0.91}'
                    )
                }
            },
        )

    result = AIProviderChain(
        ProviderSettings(), transport=httpx.MockTransport(handler)
    ).generate(
        schema=Suggestion,
        system_prompt="Classify the request.",
        user_prompt="Where are my conditions?",
        fallback=_fallback,
    )

    assert result.mode == "ollama"
    assert result.value.category_id == "documents"
    assert result.value.confidence == 0.91


def test_google_is_used_after_ollama_failure() -> None:
    settings = ProviderSettings(google_gemma_api_key="restricted-test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "ollama.test":
            return httpx.Response(503, json={"error": "not loaded"})
        assert request.headers["x-goog-api-key"] == "restricted-test-key"
        assert "gemma-4-26b-a4b-it:generateContent" in str(request.url)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": (
                                        '{"category_id":"credit","summary":"Credit question",'
                                        '"confidence":0.83}'
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    result = AIProviderChain(settings, transport=httpx.MockTransport(handler)).generate(
        schema=Suggestion,
        system_prompt="Classify the request.",
        user_prompt="Question about credit",
        fallback=_fallback,
    )

    assert result.mode == "google"
    assert result.value.category_id == "credit"


def test_invalid_provider_output_falls_back_and_opens_circuit() -> None:
    attempts = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(200, json={"message": {"content": "not-json"}})

    chain = AIProviderChain(
        ProviderSettings(ai_provider_order="ollama,fallback"),
        transport=httpx.MockTransport(handler),
        failure_threshold=3,
    )
    for _ in range(4):
        result = chain.generate(
            schema=Suggestion,
            system_prompt="Classify.",
            user_prompt="Help",
            fallback=_fallback,
        )
        assert result.mode == "fallback"

    assert attempts == 3


def test_redaction_removes_identity_and_contact_values() -> None:
    text = (
        "Person 900101-1234 uses alex@example.se, phone +46 70 123 45 67 "
        "and account 1234 5678 9012."
    )
    redacted = redact_sensitive_data(text)

    assert "900101-1234" not in redacted
    assert "alex@example.se" not in redacted
    assert "+46 70 123 45 67" not in redacted
    assert "1234 5678 9012" not in redacted
    assert "[redacted" in redacted
