"""Add mood_tags, article card_type, and reviewer_role

Revision ID: 0003_mood_tags_and_roles
Revises: 0002_packs_and_blobs
Create Date: 2026-12-06
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0003_mood_tags_and_roles"
down_revision = "0002_packs_and_blobs"
branch_labels = None
depends_on = None


def _cols(inspector, table_name: str) -> set[str]:
    return {c["name"] for c in inspector.get_columns(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    for tbl in ("quran_items", "hadith_items", "dua_items", "articles"):
        cols = _cols(inspector, tbl)
        with op.batch_alter_table(tbl) as batch:
            if "mood_tags" not in cols:
                batch.add_column(sa.Column("mood_tags", sa.JSON(), nullable=False, server_default="[]"))
            if tbl == "articles" and "card_type" not in cols:
                batch.add_column(sa.Column("card_type", sa.String(length=32), nullable=False, server_default="Wellbeing tip"))

    cr_cols = _cols(inspector, "content_reviews")
    with op.batch_alter_table("content_reviews") as batch:
        if "reviewer_role" not in cr_cols:
            batch.add_column(sa.Column("reviewer_role", sa.String(length=32), nullable=False, server_default="scholar_reviewer"))


def downgrade() -> None:
    pass
