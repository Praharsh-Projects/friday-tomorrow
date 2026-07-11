from __future__ import annotations

from fastapi.testclient import TestClient


def test_all_product_simulations_are_deterministic_and_non_mutating(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    initial = {
        item["id"]: item["balanceMinor"]
        for item in client.get("/v1/products", headers=auth_headers).json()["items"]
    }
    scenarios = [
        (
            "prod-mortgage",
            {"kind": "mortgageRateChange", "rateChangeBps": 100, "horizonMonths": 24},
        ),
        (
            "prod-mortgage",
            {"kind": "mortgageExtraPayment", "amountMinor": 1_000_000},
        ),
        (
            "prod-credit",
            {"kind": "creditRepayment", "amountMinor": 100_000, "horizonMonths": 18},
        ),
        (
            "prod-savings",
            {
                "kind": "savingsGoal",
                "amountMinor": 75_000,
                "targetAmountMinor": 25_000_000,
                "horizonMonths": 36,
            },
        ),
    ]
    for product_id, payload in scenarios:
        first = client.post(
            f"/v1/products/{product_id}/simulations", headers=auth_headers, json=payload
        )
        second = client.post(
            f"/v1/products/{product_id}/simulations", headers=auth_headers, json=payload
        )
        assert first.status_code == 200, first.text
        assert first.json() == second.json()
        assert first.json()["productId"] == product_id
        assert first.json()["kind"] == payload["kind"]
        assert first.json()["assumptions"]
        assert isinstance(first.json()["projected"]["balanceMinor"], int)

    after = {
        item["id"]: item["balanceMinor"]
        for item in client.get("/v1/products", headers=auth_headers).json()["items"]
    }
    assert after == initial


def test_simulation_discriminator_validates_input_and_product_type(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    missing_input = client.post(
        "/v1/products/prod-mortgage/simulations",
        headers=auth_headers,
        json={"kind": "mortgageRateChange"},
    )
    assert missing_input.status_code == 422
    assert missing_input.json()["code"] == "validation_error"

    wrong_product = client.post(
        "/v1/products/prod-savings/simulations",
        headers=auth_headers,
        json={"kind": "creditRepayment", "amountMinor": 100_000},
    )
    assert wrong_product.status_code == 422
    assert wrong_product.json()["code"] == "simulation_not_supported"

