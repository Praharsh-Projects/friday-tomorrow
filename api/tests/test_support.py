from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai import SupportAIService, redact_sensitive_data
from app.ai_providers import AIProviderChain
from app.config import Settings
from app.models import SupportCategory


def test_ai_fallback_is_deterministic_and_always_available(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    first = client.post(
        "/v1/support/assist",
        headers=auth_headers,
        json={"description": "Jag undrar hur min nya bolåneränta påverkar amorteringen."},
    )
    second = client.post(
        "/v1/support/assist",
        headers=auth_headers,
        json={"description": "Jag undrar hur min nya bolåneränta påverkar amorteringen."},
    )
    assert first.status_code == 200
    assert first.json() == second.json()
    assert first.json()["mode"] == "fallback"
    assert first.json()["categoryId"] == "cat-loan"
    assert 0 <= first.json()["confidence"] <= 1


def test_case_create_reply_and_idempotency(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "categoryId": "cat-documents",
        "subject": "Jag saknar ett besked",
        "description": "Mitt senaste kreditbesked syns inte i dokumentlistan.",
    }
    headers = {**auth_headers, "Idempotency-Key": "create-case-1"}
    first = client.post("/v1/cases", headers=headers, json=payload)
    second = client.post("/v1/cases", headers=headers, json=payload)
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["caseNumber"] == second.json()["caseNumber"]
    case_id = first.json()["id"]

    reply_headers = {**auth_headers, "Idempotency-Key": "reply-1"}
    reply = client.post(
        f"/v1/cases/{case_id}/messages",
        headers=reply_headers,
        json={"body": "Jag har kontrollerat igen, men det saknas fortfarande."},
    )
    repeated = client.post(
        f"/v1/cases/{case_id}/messages",
        headers=reply_headers,
        json={"body": "Jag har kontrollerat igen, men det saknas fortfarande."},
    )
    assert reply.status_code == repeated.status_code == 201
    assert len(reply.json()["messages"]) == len(repeated.json()["messages"]) == 1
    listing = client.get("/v1/cases", headers=auth_headers).json()
    assert any(case["id"] == case_id for case in listing["items"])
    assert listing["openCount"] == 2


def test_invalid_case_category_uses_stable_error_contract(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post(
        "/v1/cases",
        headers=auth_headers,
        json={
            "categoryId": "does-not-exist",
            "subject": "Ett tydligt ämne",
            "description": "Det här är en tillräckligt lång beskrivning.",
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "invalid_category"


def _categories() -> list[SupportCategory]:
    return [
        SupportCategory(
            id="cat-loan",
            label_sv="Lån",
            label_en="Loans",
            description_sv="Lån",
            description_en="Loans",
            keywords_json=["loan", "lån"],
            sort_order=1,
        ),
        SupportCategory(
            id="cat-other",
            label_sv="Övrigt",
            label_en="Other",
            description_sv="Övrigt",
            description_en="Other",
            keywords_json=[],
            sort_order=2,
        ),
    ]


def test_ollama_mode_uses_structured_output_and_redacts_data() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        captured.update(body)
        return httpx.Response(
            200,
            json={
                "message": {
                    "content": (
                        '{"categoryId":"cat-loan","summary":"Question about loan",'
                        '"confidence":0.91}'
                    )
                }
            },
        )

    settings = Settings(
        ai_provider_order="ollama,fallback",
        ollama_base_url="http://ollama.test",
        auto_seed=False,
    )
    provider_chain = AIProviderChain(settings, transport=httpx.MockTransport(handler))
    result = SupportAIService(settings, provider_chain=provider_chain).assist(
        "My loan 900101-1234 uses account 1234 5678 9012 3456", _categories()
    )
    assert result.mode == "ollama"
    assert captured["model"] == "gemma4:12b"
    assert isinstance(captured["format"], dict)
    messages = captured["messages"]
    assert isinstance(messages, list)
    user_content = messages[1]["content"]
    assert "900101-1234" not in user_content
    assert "1234 5678 9012 3456" not in user_content


def test_provider_error_or_invalid_output_falls_back() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"message": {"content": "invalid"}})

    settings = Settings(
        ai_provider_order="ollama,fallback",
        ollama_base_url="http://ollama.test",
        auto_seed=False,
    )
    result = SupportAIService(
        settings,
        provider_chain=AIProviderChain(settings, transport=httpx.MockTransport(handler)),
    ).assist(
        "I need help with my loan", _categories()
    )
    assert result.mode == "fallback"
    assert result.category_id == "cat-loan"


@pytest.mark.parametrize(
    "source",
    [
        "Person 900101-1234 needs help",
        "Email elin@example.com about the case",
        "Account 1234-5678-9012-3456 is wrong",
    ],
)
def test_sensitive_data_redaction(source: str) -> None:
    assert "[redacted" in redact_sensitive_data(source)
