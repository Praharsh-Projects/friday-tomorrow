from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def test_app(tmp_path) -> FastAPI:  # type: ignore[no-untyped-def]
    settings = Settings(
        environment="test",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        jwt_secret="test-secret-that-is-not-used-outside-pytest",
        cors_origins="http://localhost:8081",
        auto_seed=True,
        auth_rate_limit=3,
        ai_provider_order="fallback",
    )
    return create_app(settings)


@pytest.fixture
def client(test_app: FastAPI) -> Generator[TestClient, None, None]:
    with TestClient(test_app) as api_client:
        yield api_client


@pytest.fixture
def login(client: TestClient) -> dict[str, object]:
    response = client.post(
        "/v1/auth/login",
        json={"email": "demo@tomorrow.se", "pin": "1978", "deviceName": "pytest"},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def auth_headers(login: dict[str, object]) -> dict[str, str]:
    return {"Authorization": f"Bearer {login['accessToken']}"}
