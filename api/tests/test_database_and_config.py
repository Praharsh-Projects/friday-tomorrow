from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import inspect, select

from app.config import Settings
from app.models import Product
from app.seed import seed_database


def test_render_database_urls_are_normalized_for_psycopg() -> None:
    assert Settings(database_url="postgres://u:p@db/name").database_url == (
        "postgresql+psycopg://u:p@db/name"
    )
    assert Settings(database_url="postgresql://u:p@db/name").database_url == (
        "postgresql+psycopg://u:p@db/name"
    )


def test_cross_site_cookie_requires_https() -> None:
    with pytest.raises(ValidationError):
        Settings(cookie_samesite="none", cookie_secure=False)
    secure = Settings(cookie_samesite="none", cookie_secure=True)
    assert secure.cookie_samesite == "none"


def test_alembic_initial_migration_builds_full_schema(tmp_path: Path) -> None:
    api_dir = Path(__file__).resolve().parents[1]
    database = tmp_path / "migration.db"
    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{database}",
        "AUTO_SEED": "false",
    }
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=api_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    from sqlalchemy import create_engine

    tables = set(inspect(create_engine(f"sqlite:///{database}")).get_table_names())
    assert {
        "users",
        "products",
        "documents",
        "notices",
        "support_cases",
        "case_messages",
        "refresh_sessions",
        "audit_events",
        "step_up_grants",
        "transaction_quotes",
        "transactions",
        "ledger_entries",
        "receipts",
        "alembic_version",
    } <= tables


def test_demo_reset_restores_deterministic_product_data(
    test_app: FastAPI, client: TestClient
) -> None:
    factory = test_app.state.session_factory
    with factory() as db:
        product = db.get(Product, "prod-savings")
        assert product is not None
        product.balance_minor = 1
        db.commit()
        assert seed_database(db, reset=True)
    with factory() as db:
        restored = db.scalar(select(Product).where(Product.id == "prod-savings"))
        assert restored is not None and restored.balance_minor == 18_475_000
