"""Create the complete Tomorrow demo schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-10
"""

from alembic import op
from app import models  # noqa: F401
from app.database import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

INITIAL_TABLES = (
    "users",
    "preferences",
    "products",
    "documents",
    "notices",
    "support_categories",
    "support_cases",
    "case_messages",
    "refresh_sessions",
    "audit_events",
)


def upgrade() -> None:
    Base.metadata.create_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in INITIAL_TABLES],
        checkfirst=True,
    )


def downgrade() -> None:
    Base.metadata.drop_all(
        bind=op.get_bind(),
        tables=[Base.metadata.tables[name] for name in reversed(INITIAL_TABLES)],
        checkfirst=True,
    )
