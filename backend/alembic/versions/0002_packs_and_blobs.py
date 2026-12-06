"""Add content_packs, encrypted_blobs, dual hadith numbering & checksum columns

Revision ID: 0002_packs_and_blobs
Revises: 0001_initial_schema
Create Date: 2026-12-06
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0002_packs_and_blobs"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def _cols(inspector, table_name: str) -> set[str]:
    return {c["name"] for c in inspector.get_columns(table_name)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())

    q_cols = _cols(inspector, "quran_items")
    with op.batch_alter_table("quran_items") as batch:
        if "translator_en" not in q_cols:
            batch.add_column(sa.Column("translator_en", sa.String(length=160), nullable=False, server_default="Saheeh International"))
        if "translator_bn" not in q_cols:
            batch.add_column(sa.Column("translator_bn", sa.String(length=160), nullable=False, server_default="Muhiuddin Khan"))
        if "translator_ur" not in q_cols:
            batch.add_column(sa.Column("translator_ur", sa.String(length=160), nullable=False, server_default="Fateh Muhammad Jalandhry"))
        if "source_checksum" not in q_cols:
            batch.add_column(sa.Column("source_checksum", sa.String(length=128), nullable=False, server_default=""))

    h_cols = _cols(inspector, "hadith_items")
    with op.batch_alter_table("hadith_items") as batch:
        if "numbering_system" not in h_cols:
            batch.add_column(sa.Column("numbering_system", sa.String(length=120), nullable=False, server_default="Fath al-Bari"))
        if "sunnah_reference" not in h_cols:
            batch.add_column(sa.Column("sunnah_reference", sa.String(length=160), nullable=False, server_default=""))
        if "translator_en" not in h_cols:
            batch.add_column(sa.Column("translator_en", sa.String(length=160), nullable=False, server_default=""))
        if "translator_bn" not in h_cols:
            batch.add_column(sa.Column("translator_bn", sa.String(length=160), nullable=False, server_default=""))
        if "translator_ur" not in h_cols:
            batch.add_column(sa.Column("translator_ur", sa.String(length=160), nullable=False, server_default=""))
        if "source_checksum" not in h_cols:
            batch.add_column(sa.Column("source_checksum", sa.String(length=128), nullable=False, server_default=""))

    d_cols = _cols(inspector, "dua_items")
    with op.batch_alter_table("dua_items") as batch:
        if "translator_en" not in d_cols:
            batch.add_column(sa.Column("translator_en", sa.String(length=160), nullable=False, server_default=""))
        if "source_checksum" not in d_cols:
            batch.add_column(sa.Column("source_checksum", sa.String(length=128), nullable=False, server_default=""))

    a_cols = _cols(inspector, "articles")
    with op.batch_alter_table("articles") as batch:
        if "source_checksum" not in a_cols:
            batch.add_column(sa.Column("source_checksum", sa.String(length=128), nullable=False, server_default=""))

    if "content_packs" not in tables:
        op.create_table(
            "content_packs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("version", sa.Integer(), nullable=False, unique=True),
            sa.Column("sha256_checksum", sa.String(length=128), nullable=False),
            sa.Column("hmac_signature", sa.String(length=128), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("published_by", sa.String(length=255), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )

    if "encrypted_blobs" not in tables:
        op.create_table(
            "encrypted_blobs",
            sa.Column("id", sa.String(length=36), primary_key=True),
            sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("blob_key", sa.String(length=64), nullable=False),
            sa.Column("alg", sa.String(length=32), nullable=False, server_default="AES-256-GCM"),
            sa.Column("nonce_b64", sa.String(length=128), nullable=False),
            sa.Column("salt_b64", sa.String(length=128), nullable=False, server_default=""),
            sa.Column("ciphertext_b64", sa.Text(), nullable=False),
            sa.Column("client_version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("user_id", "blob_key", name="uq_user_blob_key"),
        )


def downgrade() -> None:
    op.drop_table("encrypted_blobs")
    op.drop_table("content_packs")
