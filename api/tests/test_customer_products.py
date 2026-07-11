from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from pypdf import PdfReader


def test_dashboard_and_product_detail_are_aggregated_and_integer_safe(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    dashboard = client.get("/v1/dashboard", headers=auth_headers)
    assert dashboard.status_code == 200
    body = dashboard.json()
    assert body["greeting"] == "Hej, Elin"
    assert body["totalAssetsMinor"] == 18_475_000
    assert body["totalDebtMinor"] == 225_745_000
    assert body["unreadNotices"] == 2
    assert body["pendingDocuments"] == 1
    assert body["openCases"] == 1
    assert body["nextActions"][0]["path"] == "/documents/doc-mortgage-terms"

    products = client.get("/v1/products", headers=auth_headers).json()["items"]
    assert {product["type"] for product in products} == {"mortgage", "credit", "savings"}
    assert all(isinstance(product["balanceMinor"], int) for product in products)
    mortgage = client.get("/v1/products/prod-mortgage", headers=auth_headers).json()
    assert mortgage["nextPaymentMinor"] == 1_245_000
    assert "doc-mortgage-terms" in mortgage["relatedDocumentIds"]


def test_authenticated_pdf_is_polished_real_pdf_and_view_state_persists(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    unauthorized = client.get("/v1/documents/doc-mortgage-terms/file")
    assert unauthorized.status_code == 401

    detail = client.get("/v1/documents/doc-mortgage-terms", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["viewedAt"] is None
    response = client.get("/v1/documents/doc-mortgage-terms/file", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "private, no-store"
    assert response.content.startswith(b"%PDF-")
    reader = PdfReader(BytesIO(response.content))
    assert len(reader.pages) == 1
    text = reader.pages[0].extract_text()
    assert "FRIDAY / TOMORROW" in text
    assert "Elin Andersson" in text
    assert "Uppdaterade bolånevillkor" in text
    assert "2026-07-08" in text
    assert "Fictional data" in text

    refreshed = client.get("/v1/documents/doc-mortgage-terms", headers=auth_headers).json()
    assert refreshed["viewedAt"] is not None


def test_document_acknowledgement_is_idempotent_and_persistent(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    listing = client.get("/v1/documents", headers=auth_headers).json()
    assert listing["pendingAcknowledgements"] == 1
    first = client.post(
        "/v1/documents/doc-mortgage-terms/acknowledge", headers=auth_headers
    )
    assert first.status_code == 200
    acknowledged_at = first.json()["acknowledgedAt"]
    assert acknowledged_at is not None
    second = client.post(
        "/v1/documents/doc-mortgage-terms/acknowledge", headers=auth_headers
    )
    assert second.json()["acknowledgedAt"] == acknowledged_at
    assert (
        client.get("/v1/documents", headers=auth_headers).json()["pendingAcknowledgements"]
        == 0
    )
    not_required = client.post(
        "/v1/documents/doc-credit-statement/acknowledge", headers=auth_headers
    )
    assert not_required.status_code == 409
    assert not_required.json()["code"] == "acknowledgement_not_required"


def test_notice_read_and_acknowledgement_flows_persist(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    notices = client.get("/v1/notices", headers=auth_headers).json()
    assert notices["unreadCount"] == 2
    detail = client.get("/v1/notices/notice-rate", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["kind"] == "action_required"

    read = client.patch(
        "/v1/notices/notice-rate/read", headers=auth_headers, json={"read": True}
    )
    assert read.json()["readAt"] is not None
    assert client.get("/v1/notices", headers=auth_headers).json()["unreadCount"] == 1
    acknowledged = client.post(
        "/v1/notices/notice-rate/acknowledge", headers=auth_headers
    )
    assert acknowledged.json()["acknowledgedAt"] is not None
    repeated = client.post("/v1/notices/notice-rate/acknowledge", headers=auth_headers)
    assert repeated.json()["acknowledgedAt"] == acknowledged.json()["acknowledgedAt"]


def test_preferences_and_localized_categories(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    updated = client.patch(
        "/v1/me/preferences",
        headers=auth_headers,
        json={"language": "en", "emailNotifications": False},
    )
    assert updated.status_code == 200
    assert updated.json() == {
        "language": "en",
        "emailNotifications": False,
        "pushNotifications": True,
    }
    assert client.get("/v1/me", headers=auth_headers).json()["preferences"] == updated.json()
    categories = client.get("/v1/support/categories", headers=auth_headers).json()["items"]
    assert categories[0]["label"] == "Loans and interest"


def test_unknown_or_unowned_resources_do_not_leak(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    for path in (
        "/v1/products/not-mine",
        "/v1/documents/not-mine",
        "/v1/notices/not-mine",
        "/v1/cases/not-mine",
    ):
        response = client.get(path, headers=auth_headers)
        assert response.status_code == 404
        assert response.json()["requestId"]
