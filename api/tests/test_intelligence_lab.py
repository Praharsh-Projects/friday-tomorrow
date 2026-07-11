from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from pypdf import PdfReader


def test_action_center_aggregates_persisted_customer_work(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/v1/action-center", headers=auth_headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] >= 2
    assert body["highPriorityCount"] >= 1
    assert body["items"][0]["priority"] == "high"
    assert body["items"][0]["actionPath"].startswith("/")
    assert {item["type"] for item in body["items"]} >= {"document", "notice"}


def test_document_explanation_is_grounded_and_persisted_in_lab_events(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    explanation = client.post(
        "/v1/documents/doc-mortgage-terms/explanations",
        headers={**auth_headers, "Accept-Language": "en"},
        json={"question": "What is the mortgage interest rate?", "language": "en"},
    )

    assert explanation.status_code == 200, explanation.text
    body = explanation.json()
    assert body["mode"] == "fallback"
    assert body["safetyState"] == "grounded"
    assert body["citations"][0]["chunkId"] == "chunk-mortgage-rate"
    assert "3.89" in body["answer"]

    events = client.get("/v1/lab/events", headers=auth_headers)
    assert events.status_code == 200, events.text
    assert any(item["type"] == "document.explained" for item in events.json()["items"])


def test_acknowledgement_receipt_is_protected_and_is_a_real_pdf(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    before = client.get(
        "/v1/documents/doc-mortgage-terms/acknowledgement-receipt", headers=auth_headers
    )
    assert before.status_code == 409

    acknowledgement = client.post(
        "/v1/documents/doc-mortgage-terms/acknowledge", headers=auth_headers, json={}
    )
    assert acknowledgement.status_code == 200, acknowledgement.text

    receipt = client.get(
        "/v1/documents/doc-mortgage-terms/acknowledgement-receipt",
        headers={**auth_headers, "Accept-Language": "en"},
    )
    assert receipt.status_code == 200, receipt.text
    assert receipt.headers["content-type"].startswith("application/pdf")
    text = PdfReader(BytesIO(receipt.content)).pages[0].extract_text()
    assert "Acknowledgement receipt" in text
    assert "TMR-ACK-" in text


def test_lab_runs_and_persists_offline_evaluation(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    overview = client.get("/v1/lab/overview", headers=auth_headers)
    assert overview.status_code == 200, overview.text
    assert overview.json()["entitled"] is True
    assert {provider["id"] for provider in overview.json()["providers"]} == {
        "ollama",
        "google",
        "fallback",
    }

    run = client.post("/v1/lab/evals", headers=auth_headers, json={"suite": "offline"})
    assert run.status_code == 200, run.text
    assert run.json()["status"] == "passed"
    assert run.json()["score"] == 1
    assert len(run.json()["results"]["checks"]) == 8

    listing = client.get("/v1/lab/evals", headers=auth_headers)
    assert listing.status_code == 200, listing.text
    assert listing.json()["items"][0]["id"] == run.json()["id"]
