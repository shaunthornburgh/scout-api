"""Add candidates

Revision ID: 002_candidates
Revises: 001_initial
Create Date: 2026-11-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "002_candidates"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "candidates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("seen_listing_id", sa.Integer(), nullable=False),
        sa.Column("property_type", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="new"),
        sa.Column("scout_name", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("analysis", postgresql.JSONB(), nullable=True),
        sa.Column("analysis_summary", sa.Text(), nullable=True),
        sa.Column("analyst_name", sa.String(length=100), nullable=True),
        sa.Column("analysed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["seen_listing_id"], ["seen_listings.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("seen_listing_id"),
    )
    op.create_index("ix_candidates_property_type", "candidates", ["property_type"])
    op.create_index("ix_candidates_status", "candidates", ["status"])


def downgrade() -> None:
    op.drop_index("ix_candidates_status", table_name="candidates")
    op.drop_index("ix_candidates_property_type", table_name="candidates")
    op.drop_table("candidates")
