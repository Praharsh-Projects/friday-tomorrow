from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.errors import APIError
from app.models import RefreshSession, StepUpGrant, User

password_hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
bearer = HTTPBearer(auto_error=False)


def hash_pin(pin: str) -> str:
    return password_hasher.hash(pin)


def verify_pin(pin: str, pin_hash: str) -> bool:
    try:
        return password_hasher.verify(pin_hash, pin)
    except (VerificationError, InvalidHashError):
        return False


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def create_access_token(
    user_id: str, settings: Settings, *, session_id: str | None = None
) -> tuple[str, int]:
    now = datetime.now(UTC)
    expires = now + timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": user_id,
        "type": "access",
        "iat": now,
        "exp": expires,
        "jti": str(uuid4()),
    }
    if session_id is not None:
        payload["sid"] = session_id
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, settings.access_token_minutes * 60


def refresh_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_refresh_session(
    db: Session,
    user_id: str,
    settings: Settings,
    device_name: str,
    *,
    family_id: str | None = None,
) -> tuple[str, RefreshSession]:
    raw_token = secrets.token_urlsafe(48)
    session = RefreshSession(
        id=str(uuid4()),
        user_id=user_id,
        family_id=family_id or str(uuid4()),
        token_hash=refresh_token_hash(raw_token),
        device_name=device_name,
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
    )
    db.add(session)
    db.flush()
    return raw_token, session


def rotate_refresh_session(
    db: Session, raw_token: str, settings: Settings
) -> tuple[str, RefreshSession, User]:
    existing = db.scalar(
        select(RefreshSession).where(RefreshSession.token_hash == refresh_token_hash(raw_token))
    )
    if existing is None:
        raise APIError(401, "invalid_refresh_token", "The refresh session is invalid.")

    now = datetime.now(UTC)
    if existing.revoked_at is not None:
        db.execute(
            update(RefreshSession)
            .where(RefreshSession.family_id == existing.family_id)
            .values(revoked_at=now)
        )
        db.commit()
        raise APIError(
            401,
            "refresh_token_reuse",
            "This refresh token has already been used. Please sign in again.",
        )
    if _as_utc(existing.expires_at) <= now:
        existing.revoked_at = now
        db.commit()
        raise APIError(401, "refresh_token_expired", "The refresh session has expired.")

    user = db.get(User, existing.user_id)
    if user is None or not user.is_active:
        raise APIError(401, "account_unavailable", "The account is not available.")

    raw_new, replacement = create_refresh_session(
        db,
        existing.user_id,
        settings,
        existing.device_name,
        family_id=existing.family_id,
    )
    existing.revoked_at = now
    existing.last_used_at = now
    existing.replaced_by_id = replacement.id
    return raw_new, replacement, user


def revoke_refresh_session(db: Session, raw_token: str) -> None:
    existing = db.scalar(
        select(RefreshSession).where(RefreshSession.token_hash == refresh_token_hash(raw_token))
    )
    if existing is not None and existing.revoked_at is None:
        existing.revoked_at = datetime.now(UTC)


def create_step_up_grant(
    db: Session,
    *,
    user_id: str,
    session_id: str,
    purpose: str,
    resource_id: str,
    ttl_seconds: int = 300,
) -> tuple[str, StepUpGrant]:
    raw_token = secrets.token_urlsafe(40)
    grant = StepUpGrant(
        id=str(uuid4()),
        user_id=user_id,
        session_id=session_id,
        purpose=purpose,
        resource_id=resource_id,
        token_hash=refresh_token_hash(raw_token),
        expires_at=datetime.now(UTC) + timedelta(seconds=ttl_seconds),
    )
    db.add(grant)
    db.flush()
    return raw_token, grant


def consume_step_up_grant(
    db: Session,
    *,
    raw_token: str | None,
    user_id: str,
    session_id: str,
    purpose: str,
    resource_id: str,
) -> StepUpGrant:
    if not raw_token:
        raise APIError(403, "step_up_required", "Confirm your identity before continuing.")
    grant = db.scalar(
        select(StepUpGrant).where(StepUpGrant.token_hash == refresh_token_hash(raw_token))
    )
    now = datetime.now(UTC)
    if grant is None:
        raise APIError(403, "invalid_step_up", "The identity confirmation is invalid.")
    if grant.used_at is not None:
        raise APIError(
            403, "step_up_already_used", "This identity confirmation has already been used."
        )
    if _as_utc(grant.expires_at) <= now:
        raise APIError(403, "step_up_expired", "The identity confirmation has expired.")
    if (
        grant.user_id != user_id
        or grant.session_id != session_id
        or grant.purpose != purpose
        or grant.resource_id != resource_id
    ):
        raise APIError(
            403,
            "step_up_scope_mismatch",
            "The identity confirmation is not valid for this action.",
        )
    grant.used_at = now
    db.flush()
    return grant


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise APIError(401, "authentication_required", "Please sign in to continue.")
    settings: Settings = request.app.state.settings
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise APIError(401, "access_token_expired", "Your session has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise APIError(401, "invalid_access_token", "The access token is invalid.") from exc

    if payload.get("type") != "access" or not isinstance(payload.get("sub"), str):
        raise APIError(401, "invalid_access_token", "The access token is invalid.")
    user = db.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise APIError(401, "account_unavailable", "The account is not available.")
    session_id = payload.get("sid")
    if isinstance(session_id, str):
        refresh_session = db.get(RefreshSession, session_id)
        if (
            refresh_session is None
            or refresh_session.user_id != user.id
            or refresh_session.revoked_at is not None
            or _as_utc(refresh_session.expires_at) <= datetime.now(UTC)
        ):
            raise APIError(401, "session_unavailable", "The session is no longer active.")
    request.state.auth_session_id = session_id
    request.state.access_token_id = payload.get("jti")
    return user
