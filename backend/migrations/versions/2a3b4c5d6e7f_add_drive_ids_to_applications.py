"""add_drive_ids_to_applications

Revision ID: 2a3b4c5d6e7f
Revises: f5fe7755fd78
Create Date: 2026-05-09 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '2a3b4c5d6e7f'
down_revision: Union[str, Sequence[str], None] = 'f5fe7755fd78'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('applications', sa.Column('drive_subfolder_id', sa.Text(), nullable=True))
    op.add_column('applications', sa.Column('drive_cv_doc_id', sa.Text(), nullable=True))
    op.add_column('applications', sa.Column('drive_cover_letter_doc_id', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('applications', 'drive_cover_letter_doc_id')
    op.drop_column('applications', 'drive_cv_doc_id')
    op.drop_column('applications', 'drive_subfolder_id')
