"""Add default timestamp to chats

Revision ID: 715351c02bc3
Revises: 679247180654
Create Date: 2025-08-29 16:08:54.349218

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '715351c02bc3'
down_revision: Union[str, Sequence[str], None] = '679247180654'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "chats",
        "timestamp",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("NOW()")  # ✅ Postgres default
    )

def downgrade() -> None:
    op.alter_column(
        "chats",
        "timestamp",
        existing_type=sa.DateTime(timezone=True),
        nullable=False,
        server_default=None
    )
