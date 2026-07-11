from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import AuditEvent, RefreshSession, User


def test_health_and_error_envelope(client: TestClient) -> None:
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").json() == {"status": "ready"}

    response = client.get("/v1/me", headers={"X-Request-ID": "interview-check"})
    assert response.status_code == 401
    assert response.json() == {
        "code": "authentication_required",
        "message": "Please sign in to continue.",
        "requestId": "interview-check",
    }
    assert response.headers["X-Request-ID"] == "interview-check"


def test_login_uses_argon2_and_returns_fictional_customer(
    client: TestClient, test_app: FastAPI
) -> None:
    invalid = client.post(
        "/v1/auth/login", json={"email": "demo@tomorrow.se", "pin": "0000"}
    )
    assert invalid.status_code == 401
    assert invalid.json()["code"] == "invalid_credentials"

    response = client.post(
        "/v1/auth/login",
        headers={"X-Client-Platform": "web"},
        json={"email": "demo@tomorrow.se", "pin": "1978", "deviceName": "Browser"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["refreshToken"] is None
    assert body["expiresIn"] == 900
    assert body["user"]["firstName"] == "Elin"
    assert body["user"]["personalNumberMasked"].endswith("XXXX")
    assert "tomorrow_refresh" in response.cookies

    with test_app.state.session_factory() as db:
        user = db.scalar(select(User).where(User.email == "demo@tomorrow.se"))
        assert user is not None and user.pin_hash.startswith("$argon2id$")
        assert db.scalar(select(AuditEvent).where(AuditEvent.event_type == "auth.login"))


def test_refresh_rotation_detects_reuse_and_revokes_family(
    client: TestClient, login: dict[str, object], test_app: FastAPI
) -> None:
    first_refresh = str(login["refreshToken"])
    rotated = client.post("/v1/auth/refresh", json={"refreshToken": first_refresh})
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refreshToken"]
    assert second_refresh and second_refresh != first_refresh

    reuse = client.post("/v1/auth/refresh", json={"refreshToken": first_refresh})
    assert reuse.status_code == 401
    assert reuse.json()["code"] == "refresh_token_reuse"

    family_revoked = client.post("/v1/auth/refresh", json={"refreshToken": second_refresh})
    assert family_revoked.status_code == 401
    assert family_revoked.json()["code"] == "refresh_token_reuse"
    with test_app.state.session_factory() as db:
        sessions = list(db.scalars(select(RefreshSession)).all())
        assert sessions and all(session.revoked_at is not None for session in sessions)


def test_logout_revokes_native_refresh_token(
    client: TestClient, login: dict[str, object]
) -> None:
    refresh_token = str(login["refreshToken"])
    response = client.post("/v1/auth/logout", json={"refreshToken": refresh_token})
    assert response.status_code == 204
    assert response.content == b""
    rejected = client.post("/v1/auth/refresh", json={"refreshToken": refresh_token})
    assert rejected.status_code == 401


def test_login_rate_limit_is_scoped_and_returns_retry_after(client: TestClient) -> None:
    for _ in range(3):
        response = client.post(
            "/v1/auth/login", json={"email": "demo@tomorrow.se", "pin": "0000"}
        )
        assert response.status_code == 401
    limited = client.post(
        "/v1/auth/login", json={"email": "demo@tomorrow.se", "pin": "0000"}
    )
    assert limited.status_code == 429
    assert limited.json()["code"] == "rate_limited"
    assert int(limited.headers["Retry-After"]) >= 1


def test_login_validation_uses_camel_case_error_envelope(client: TestClient) -> None:
    response = client.post(
        "/v1/auth/login", json={"email": "not-an-email", "pin": "abcd"}
    )
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert set(body["fieldErrors"]) == {"email", "pin"}

