"""011 fix schema inconsistencies

Revision ID: c011a1b2c3d4
Revises: d298cd5417c3
Create Date: 2026-12-25

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c011a1b2c3d4"
down_revision: str | Sequence[str] | None = "d298cd5417c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column("otp_blacklist", "email", existing_type=sa.String(length=50), type_=sa.String(length=255))
    op.drop_index(op.f("ix_pastes_expires_at"), table_name="pastes")


def downgrade() -> None:
    """Downgrade schema."""
    op.create_index(op.f("ix_pastes_expires_at"), "pastes", ["expires_at"], unique=False)
    op.alter_column("otp_blacklist", "email", existing_type=sa.String(length=255), type_=sa.String(length=50))
