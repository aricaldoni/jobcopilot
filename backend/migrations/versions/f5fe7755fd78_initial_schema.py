"""initial_schema

Revision ID: f5fe7755fd78
Revises:
Create Date: 2026-05-06 18:08:58.418882

"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op


revision: str = 'f5fe7755fd78'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- users ---
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('google_id', sa.String(), nullable=False),
        sa.Column('email', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('professional_name', sa.String(), nullable=True),
        sa.Column('picture_url', sa.String(), nullable=True),
        sa.Column('preferred_language', sa.String(), nullable=True),
        sa.Column('drive_folder_id', sa.String(), nullable=True),
        sa.Column('sheet_id', sa.String(), nullable=True),
        sa.Column('google_refresh_token', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('google_id'),
    )

    # --- base_cvs ---
    op.create_table(
        'base_cvs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_base_cvs_user_id', 'base_cvs', ['user_id'])
    op.create_index('ix_base_cvs_user_id_is_active', 'base_cvs', ['user_id', 'is_active'])

    # --- applications ---
    op.create_table(
        'applications',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('company', sa.Text(), nullable=False),
        sa.Column('job_title', sa.Text(), nullable=False),
        sa.Column('job_url', sa.Text(), nullable=True),
        sa.Column('job_description', sa.Text(), nullable=False),
        sa.Column('fit_score', sa.String(), nullable=False),
        sa.Column('fit_summary', sa.Text(), nullable=True),
        sa.Column('fit_strengths', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'"), nullable=False),
        sa.Column('fit_gaps', postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'"), nullable=False),
        sa.Column('tailored_cv', sa.Text(), nullable=True),
        sa.Column('cover_letter', sa.Text(), nullable=True),
        sa.Column('language', sa.String(), server_default=sa.text("'es'"), nullable=False),
        sa.Column('sufficient', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('analysis_result', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('claude_input_tokens', sa.Integer(), nullable=True),
        sa.Column('claude_output_tokens', sa.Integer(), nullable=True),
        sa.Column('application_date', sa.Date(), server_default=sa.text('CURRENT_DATE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint(
            "fit_score IN ('STRONG', 'MODERATE', 'WEAK', 'INSUFFICIENT')",
            name='ck_applications_fit_score',
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_applications_user_id', 'applications', ['user_id'])
    op.create_index('ix_applications_user_id_created_at', 'applications', ['user_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_applications_user_id_created_at', table_name='applications')
    op.drop_index('ix_applications_user_id', table_name='applications')
    op.drop_table('applications')

    op.drop_index('ix_base_cvs_user_id_is_active', table_name='base_cvs')
    op.drop_index('ix_base_cvs_user_id', table_name='base_cvs')
    op.drop_table('base_cvs')

    op.drop_table('users')
