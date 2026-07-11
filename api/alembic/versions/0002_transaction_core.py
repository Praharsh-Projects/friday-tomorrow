"""Add resource-bound step-up and transaction ledger persistence.

Revision ID: 0002_transaction_core
Revises: 0001_initial
Create Date: 2026-07-10
"""

from alembic import op
from app import models  # noqa: F401
from app.database import Base

revision = "0002_transaction_core"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

TRANSACTION_TABLES = (
    "step_up_grants",
    "transaction_quotes",
    "transactions",
    "ledger_entries",
    "receipts",
)


def upgrade() -> None:
    Base.metadata.create_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in TRANSACTION_TABLES],
        checkfirst=True,
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in reversed(TRANSACTION_TABLES)],
        checkfirst=True,
    )
