"""add measurement parameter

Revision ID: 8c1f0e7b2d35
Revises: 4206b9a6da16
Create Date: 2026-12-16 19:20:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "8c1f0e7b2d35"
down_revision: Union[str, None] = "4206b9a6da16"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Only temperature was measured before this revision.
    op.add_column(
        "measurements",
        sa.Column("parameter", sa.Text(), nullable=False, server_default="temperature"),
    )
    op.alter_column("measurements", "parameter", server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("measurements", "parameter")
