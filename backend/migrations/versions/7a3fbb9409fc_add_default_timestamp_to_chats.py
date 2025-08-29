"""add default timestamp to chats

Revision ID: 7a3fbb9409fc
Revises: 715351c02bc3
Create Date: 2025-08-29 16:11:22.780000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7a3fbb9409fc'
down_revision: Union[str, Sequence[str], None] = '715351c02bc3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
