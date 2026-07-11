"""Add document retrieval, outbox events, and persisted AI evaluations.

Revision ID: 0003_intelligence_lab
Revises: 0002_transaction_core
Create Date: 2026-07-10
"""

from alembic import op
from app import models  # noqa: F401
from app.database import Base

revision = "0003_intelligence_lab"
down_revision = "0002_transaction_core"
branch_labels = None
depends_on = None

TABLES = ("document_chunks", "outbox_events", "ai_eval_runs")


def upgrade() -> None:
    Base.metadata.create_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in TABLES],
        checkfirst=True,
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in reversed(TABLES)],
        checkfirst=True,
    )
