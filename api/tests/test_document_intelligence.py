from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.ai_providers import AIProviderChain
from app.document_intelligence import (
    DocumentExplanationService,
    DocumentPassage,
    rank_passages,
)


@dataclass
class ProviderSettings:
    ai_provider_order: str = "fallback"
    ai_timeout_seconds: float = 1
    ollama_base_url: str = "http://ollama.test"
    ollama_model: str = "gemma4:12b"
    google_gemma_api_key: str | None = None
    google_gemma_model: str = "gemma-4-26b-a4b-it"

    @property
    def effective_google_gemma_api_key(self) -> str | None:
        return self.google_gemma_api_key


PASSAGES = [
    DocumentPassage(
        chunk_id="terms-interest",
        page=1,
        section="Interest",
        text="The variable mortgage interest rate is 3.42 percent from 1 July.",
    ),
    DocumentPassage(
        chunk_id="terms-payment",
        page=2,
        section="Payments",
        text="The next ordinary mortgage payment is due on 28 July.",
    ),
]


def test_rank_passages_returns_only_supported_context() -> None:
    ranked = rank_passages("What is the mortgage interest rate?", PASSAGES)

    assert [passage.chunk_id for passage, _score in ranked] == ["terms-interest"]
    assert ranked[0][1] > 0


def test_deterministic_explanation_contains_exact_citation() -> None:
    service = DocumentExplanationService(AIProviderChain(ProviderSettings()))

    result = service.explain(
        document_id="doc-1",
        question="What is the mortgage interest rate?",
        language="en",
        passages=PASSAGES,
        request_id="request-1",
    )

    assert result.mode == "fallback"
    assert result.safety_state == "grounded"
    assert result.request_id == "request-1"
    assert result.citations[0].chunk_id == "terms-interest"
    assert result.citations[0].page == 1
    assert "3.42 percent" in result.answer


def test_deterministic_explanation_uses_swedish_parallel_source() -> None:
    service = DocumentExplanationService(AIProviderChain(ProviderSettings()))
    passages = [
        DocumentPassage(
            chunk_id="terms-rate",
            page=1,
            section="Aktuell ränta / Current rate",
            text=(
                "[[sv]]Räntan kan ändras när en ny ränteperiod börjar."
                "[[en]]The rate can change when a new interest period begins."
            ),
        )
    ]

    result = service.explain(
        document_id="doc-1",
        question="När kan räntan ändras?",
        language="sv",
        passages=passages,
        request_id="request-sv",
    )

    assert result.safety_state == "grounded"
    assert result.citations[0].chunk_id == "terms-rate"
    assert "Räntan kan ändras" in result.answer


def test_unknown_question_is_not_answered() -> None:
    service = DocumentExplanationService(AIProviderChain(ProviderSettings()))

    result = service.explain(
        document_id="doc-1",
        question="Can I buy a car next year?",
        language="en",
        passages=PASSAGES,
        request_id="request-2",
    )

    assert result.safety_state == "insufficientEvidence"
    assert result.citations == []
    assert result.confidence == 0


def test_provider_cannot_invent_a_citation() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": (
                        '{"answer":"Unsupported answer","citation_ids":["invented"],'
                        '"confidence":0.99}'
                    )
                }
            },
        )

    settings = ProviderSettings(ai_provider_order="ollama,fallback")
    service = DocumentExplanationService(
        AIProviderChain(settings, transport=httpx.MockTransport(handler))
    )

    result = service.explain(
        document_id="doc-1",
        question="What is the mortgage interest rate?",
        language="en",
        passages=PASSAGES,
        request_id="request-3",
    )

    assert result.mode == "fallback"
    assert result.citations[0].chunk_id == "terms-interest"
    assert "Unsupported" not in result.answer
