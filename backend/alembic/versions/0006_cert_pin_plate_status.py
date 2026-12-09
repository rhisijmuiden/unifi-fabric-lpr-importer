"""console certificate pin, plate status and audit index

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-09 22:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0006'
down_revision: Union[str, None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('consoles', sa.Column('cert_sha256', sa.String(length=64), nullable=False, server_default=''))
    op.add_column('console_plates', sa.Column('active', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index('ix_audit_log_action_target_created', 'audit_log', ['action', 'target', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_audit_log_action_target_created', table_name='audit_log')
    op.drop_column('console_plates', 'active')
    op.drop_column('consoles', 'cert_sha256')
