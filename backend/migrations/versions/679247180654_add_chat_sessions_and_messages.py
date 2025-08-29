"""add chat sessions and messages

Revision ID: 679247180654
Revises: 9964b5c4b0af
Create Date: 2025-08-29 15:18:33.276176
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '679247180654'
down_revision: Union[str, Sequence[str], None] = '9964b5c4b0af'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Upgrade schema."""

    # --- Fix existing NULL timestamps ---
    op.execute("UPDATE chats SET timestamp = NOW() WHERE timestamp IS NULL")

    # Make timestamp NOT NULL
    op.alter_column(
        'chats',
        'timestamp',
        existing_type=postgresql.TIMESTAMP(timezone=True),
        nullable=False
    )

    # Make session_id in chats required
    op.alter_column(
        'chats',
        'session_id',
        existing_type=sa.INTEGER(),
        nullable=False
    )
    op.create_index(op.f('ix_chats_session_id'), 'chats', ['session_id'], unique=False)
    op.drop_constraint(op.f('chats_session_id_fkey'), 'chats', type_='foreignkey')
    op.create_foreign_key(
        None, 'chats', 'sessions',
        ['session_id'], ['id'],
        ondelete='CASCADE'
    )

    # Documents → Users relation with cascade
    op.alter_column('documents', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=False,
               existing_server_default=sa.text('now()'))
    op.create_index(op.f('ix_documents_user_id'), 'documents', ['user_id'], unique=False)
    op.drop_constraint(op.f('documents_user_id_fkey'), 'documents', type_='foreignkey')
    op.create_foreign_key(
        None, 'documents', 'users',
        ['user_id'], ['id'],
        ondelete='CASCADE'
    )

    # Knowledge table adjustments
    op.alter_column('knowledge', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=False,
               existing_server_default=sa.text('now()'))
    op.create_index(op.f('ix_knowledge_topic'), 'knowledge', ['topic'], unique=False)

    # Sessions → Users relation with cascade
    op.alter_column('sessions', 'created_at',
               existing_type=postgresql.TIMESTAMP(),
               type_=sa.DateTime(timezone=True),
               nullable=False)
    op.alter_column('sessions', 'user_id',
               existing_type=sa.INTEGER(),
               nullable=False)
    op.create_index(op.f('ix_sessions_user_id'), 'sessions', ['user_id'], unique=False)
    op.drop_constraint(op.f('sessions_user_id_fkey'), 'sessions', type_='foreignkey')
    op.create_foreign_key(
        None, 'sessions', 'users',
        ['user_id'], ['id'],
        ondelete='CASCADE'
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Sessions
    op.drop_constraint(None, 'sessions', type_='foreignkey')
    op.create_foreign_key(op.f('sessions_user_id_fkey'), 'sessions', 'users', ['user_id'], ['id'])
    op.drop_index(op.f('ix_sessions_user_id'), table_name='sessions')
    op.alter_column('sessions', 'user_id',
               existing_type=sa.INTEGER(),
               nullable=True)
    op.alter_column('sessions', 'created_at',
               existing_type=sa.DateTime(timezone=True),
               type_=postgresql.TIMESTAMP(),
               nullable=True)

    # Knowledge
    op.drop_index(op.f('ix_knowledge_topic'), table_name='knowledge')
    op.alter_column('knowledge', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=True,
               existing_server_default=sa.text('now()'))

    # Documents
    op.drop_constraint(None, 'documents', type_='foreignkey')
    op.create_foreign_key(op.f('documents_user_id_fkey'), 'documents', 'users', ['user_id'], ['id'])
    op.drop_index(op.f('ix_documents_user_id'), table_name='documents')
    op.alter_column('documents', 'created_at',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=True,
               existing_server_default=sa.text('now()'))

    # Chats
    op.drop_constraint(None, 'chats', type_='foreignkey')
    op.create_foreign_key(op.f('chats_session_id_fkey'), 'chats', 'sessions', ['session_id'], ['id'])
    op.drop_index(op.f('ix_chats_session_id'), table_name='chats')
    op.alter_column('chats', 'timestamp',
               existing_type=postgresql.TIMESTAMP(timezone=True),
               nullable=True)
    op.alter_column('chats', 'session_id',
               existing_type=sa.INTEGER(),
               nullable=True)
