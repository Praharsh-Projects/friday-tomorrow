from __future__ import annotations

from datetime import UTC, datetime, timedelta
from io import BytesIO

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import select

from app.models import StepUpGrant, Transaction, TransactionQuote


def _quote(
    client: TestClient,
    headers: dict[str, str],
    *,
    kind: str = "ownProductTransfer",
    target: str = "prod-credit",
    amount: int = 100_000,
) -> dict[str, object]:
    response = client.post(
        "/v1/transactions/quotes",
        headers=headers,
        json={
            "kind": kind,
            "sourceProductId": "prod-savings",
            "targetProductId": target,
            "amountMinor": amount,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _step_up(
    client: TestClient,
    headers: dict[str, str],
    *,
    purpose: str,
    resource_id: str,
) -> dict[str, object]:
    response = client.post(
        "/v1/auth/step-up",
        headers=headers,
        json={"pin": "1978", "purpose": purpose, "resourceId": resource_id},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_immediate_transfer_is_step_up_protected_balanced_and_idempotent(
    client: TestClient, auth_headers: dict[str, str], test_app: FastAPI
) -> None:
    quote = _quote(client, auth_headers)
    assert quote["execution"] == "immediate"
    assert quote["requiresStepUp"] is True
    assert quote["scheduledFor"] is None

    without_step_up = client.post(
        "/v1/transactions",
        headers={**auth_headers, "Idempotency-Key": "transfer-1"},
        json={"quoteId": quote["id"]},
    )
    assert without_step_up.status_code == 403
    assert without_step_up.json()["code"] == "step_up_required"

    grant = _step_up(
        client, auth_headers, purpose="transaction", resource_id=str(quote["id"])
    )
    before = {
        item["id"]: item["balanceMinor"]
        for item in client.get("/v1/products", headers=auth_headers).json()["items"]
    }
    confirmation_headers = {
        **auth_headers,
        "Idempotency-Key": "transfer-1",
        "X-Step-Up-Token": str(grant["stepUpToken"]),
    }
    confirmed = client.post(
        "/v1/transactions",
        headers=confirmation_headers,
        json={"quoteId": quote["id"]},
    )
    assert confirmed.status_code == 201, confirmed.text
    transaction = confirmed.json()
    assert transaction["status"] == "completed"
    assert transaction["cancellable"] is False
    assert transaction["scheduledFor"] is None
    assert {entry["direction"] for entry in transaction["ledgerEntries"]} == {
        "debit",
        "credit",
    }
    debit = sum(
        entry["amountMinor"]
        for entry in transaction["ledgerEntries"]
        if entry["direction"] == "debit"
    )
    credit = sum(
        entry["amountMinor"]
        for entry in transaction["ledgerEntries"]
        if entry["direction"] == "credit"
    )
    assert debit == credit == quote["amountMinor"]

    after = {
        item["id"]: item["balanceMinor"]
        for item in client.get("/v1/products", headers=auth_headers).json()["items"]
    }
    assert after["prod-savings"] == before["prod-savings"] - quote["amountMinor"]
    assert after["prod-credit"] == before["prod-credit"] - quote["amountMinor"]

    replay = client.post(
        "/v1/transactions",
        headers={**auth_headers, "Idempotency-Key": "transfer-1"},
        json={"quoteId": quote["id"]},
    )
    assert replay.status_code == 201
    assert replay.json()["id"] == transaction["id"]
    after_replay = {
        item["id"]: item["balanceMinor"]
        for item in client.get("/v1/products", headers=auth_headers).json()["items"]
    }
    assert after_replay == after

    receipt = client.get(
        f"/v1/transactions/{transaction['id']}/receipt", headers=auth_headers
    )
    assert receipt.status_code == 200
    assert receipt.content.startswith(b"%PDF-")
    text = PdfReader(BytesIO(receipt.content)).pages[0].extract_text()
    assert transaction["reference"] in text
    assert "Transaction receipt" in text
    assert "Elin Andersson" in text

    with test_app.state.session_factory() as db:
        stored = db.scalar(select(Transaction).where(Transaction.id == transaction["id"]))
        assert stored is not None and stored.status == "completed"
        used_grant = db.scalar(
            select(StepUpGrant).where(StepUpGrant.resource_id == quote["id"])
        )
        assert used_grant is not None and used_grant.used_at is not None


def test_idempotency_conflict_and_step_up_scope_are_rejected(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    first_quote = _quote(client, auth_headers, amount=100_000)
    first_grant = _step_up(
        client, auth_headers, purpose="transaction", resource_id=str(first_quote["id"])
    )
    first = client.post(
        "/v1/transactions",
        headers={
            **auth_headers,
            "Idempotency-Key": "same-key",
            "X-Step-Up-Token": str(first_grant["stepUpToken"]),
        },
        json={"quoteId": first_quote["id"]},
    )
    assert first.status_code == 201

    second_quote = _quote(client, auth_headers, amount=110_000)
    conflict = client.post(
        "/v1/transactions",
        headers={**auth_headers, "Idempotency-Key": "same-key"},
        json={"quoteId": second_quote["id"]},
    )
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "idempotency_conflict"

    wrong_scope = client.post(
        "/v1/transactions",
        headers={
            **auth_headers,
            "Idempotency-Key": "new-key",
            "X-Step-Up-Token": str(first_grant["stepUpToken"]),
        },
        json={"quoteId": second_quote["id"]},
    )
    assert wrong_scope.status_code == 403
    assert wrong_scope.json()["code"] == "step_up_already_used"


def test_expired_transaction_quote_cannot_be_confirmed(
    client: TestClient, auth_headers: dict[str, str], test_app: FastAPI
) -> None:
    quote = _quote(client, auth_headers)
    with test_app.state.session_factory() as db:
        stored = db.get(TransactionQuote, quote["id"])
        assert stored is not None
        stored.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()

    expired = client.post(
        "/v1/auth/step-up",
        headers=auth_headers,
        json={"pin": "1978", "purpose": "transaction", "resourceId": quote["id"]},
    )
    assert expired.status_code == 409
    assert expired.json()["code"] == "quote_expired"


def test_mortgage_extra_payment_is_scheduled_pending_and_cancellable(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    before_savings = next(
        product["balanceMinor"]
        for product in client.get("/v1/products", headers=auth_headers).json()["items"]
        if product["id"] == "prod-savings"
    )
    quote = _quote(
        client,
        auth_headers,
        kind="mortgageExtraPayment",
        target="prod-mortgage",
        amount=500_000,
    )
    assert quote["execution"] == "pending"
    scheduled = datetime.fromisoformat(str(quote["scheduledFor"]).replace("Z", "+00:00"))
    assert scheduled.weekday() < 5
    grant = _step_up(
        client, auth_headers, purpose="transaction", resource_id=str(quote["id"])
    )
    created = client.post(
        "/v1/transactions",
        headers={
            **auth_headers,
            "Idempotency-Key": "mortgage-extra-1",
            "X-Step-Up-Token": str(grant["stepUpToken"]),
        },
        json={"quoteId": quote["id"]},
    )
    assert created.status_code == 201
    transaction = created.json()
    assert transaction["status"] == "pending"
    assert transaction["cancellable"] is True
    assert transaction["scheduledFor"] == quote["scheduledFor"]
    assert transaction["ledgerEntries"] == []
    assert (
        client.get(
            f"/v1/transactions/{transaction['id']}/receipt", headers=auth_headers
        ).json()["code"]
        == "receipt_not_ready"
    )
    after_pending = next(
        product["balanceMinor"]
        for product in client.get("/v1/products", headers=auth_headers).json()["items"]
        if product["id"] == "prod-savings"
    )
    assert after_pending == before_savings

    cancelled = client.post(
        f"/v1/transactions/{transaction['id']}/cancel", headers=auth_headers
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["cancellable"] is False
    repeated = client.post(
        f"/v1/transactions/{transaction['id']}/cancel", headers=auth_headers
    )
    assert repeated.status_code == 409
    assert repeated.json()["code"] == "transaction_not_cancellable"


def test_security_sessions_require_resource_bound_step_up_and_revoke_access(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    second_login = client.post(
        "/v1/auth/login",
        json={"email": "demo@tomorrow.se", "pin": "1978", "deviceName": "Other phone"},
    ).json()
    second_headers = {"Authorization": f"Bearer {second_login['accessToken']}"}
    sessions = client.get("/v1/security/sessions", headers=auth_headers)
    assert sessions.status_code == 200
    other = next(item for item in sessions.json()["items"] if item["deviceName"] == "Other phone")
    assert other["current"] is False

    no_step_up = client.delete(f"/v1/security/sessions/{other['id']}", headers=auth_headers)
    assert no_step_up.status_code == 403
    grant = _step_up(
        client,
        auth_headers,
        purpose="sessionRevocation",
        resource_id=other["id"],
    )
    revoked = client.delete(
        f"/v1/security/sessions/{other['id']}",
        headers={**auth_headers, "X-Step-Up-Token": str(grant["stepUpToken"])},
    )
    assert revoked.status_code == 204
    assert revoked.content == b""
    blocked = client.get("/v1/me", headers=second_headers)
    assert blocked.status_code == 401
    assert blocked.json()["code"] == "session_unavailable"

    events = client.get("/v1/security/events", headers=auth_headers).json()["items"]
    event_types = {event["eventType"] for event in events}
    assert "security.step_up_created" in event_types
    assert "security.session_revoked" in event_types


def test_quote_validates_product_pair_amount_and_ownership(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    wrong_pair = client.post(
        "/v1/transactions/quotes",
        headers=auth_headers,
        json={
            "kind": "ownProductTransfer",
            "sourceProductId": "prod-mortgage",
            "targetProductId": "prod-credit",
            "amountMinor": 100_000,
        },
    )
    assert wrong_pair.status_code == 422
    assert wrong_pair.json()["code"] == "invalid_product_pair"
    too_large = client.post(
        "/v1/transactions/quotes",
        headers=auth_headers,
        json={
            "kind": "mortgageExtraPayment",
            "sourceProductId": "prod-savings",
            "targetProductId": "prod-mortgage",
            "amountMinor": 99_999_999,
        },
    )
    assert too_large.status_code == 422
    assert too_large.json()["code"] == "insufficient_funds"
    unknown = client.post(
        "/v1/transactions/quotes",
        headers=auth_headers,
        json={
            "kind": "ownProductTransfer",
            "sourceProductId": "not-owned",
            "targetProductId": "prod-credit",
            "amountMinor": 100_000,
        },
    )
    assert unknown.status_code == 404


def test_daily_transaction_limit_reserves_pending_mortgage_payments(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    quote = _quote(
        client,
        auth_headers,
        kind="mortgageExtraPayment",
        target="prod-mortgage",
        amount=4_900_000,
    )
    grant = _step_up(
        client, auth_headers, purpose="transaction", resource_id=str(quote["id"])
    )
    created = client.post(
        "/v1/transactions",
        headers={
            **auth_headers,
            "Idempotency-Key": "daily-limit-reservation",
            "X-Step-Up-Token": str(grant["stepUpToken"]),
        },
        json={"quoteId": quote["id"]},
    )
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "pending"

    exceeded = client.post(
        "/v1/transactions/quotes",
        headers=auth_headers,
        json={
            "kind": "mortgageExtraPayment",
            "sourceProductId": "prod-savings",
            "targetProductId": "prod-mortgage",
            "amountMinor": 200_000,
        },
    )
    assert exceeded.status_code == 422
    assert exceeded.json()["code"] == "daily_limit_exceeded"
