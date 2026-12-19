"""Şifre sıfırlama bağlantıları (sifre_sifirlamalar)

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-19
"""
import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sifre_sifirlamalar",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("kullanici_id", sa.Integer(), nullable=False),
        sa.Column("token_ozeti", sa.String(length=64), nullable=False),
        sa.Column("son_gecerlilik", sa.DateTime(timezone=True), nullable=False),
        sa.Column("kullanildi", sa.Boolean(), nullable=False),
        sa.Column("olusturulma", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["kullanici_id"], ["kullanicilar.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("sifre_sifirlamalar") as batch_op:
        batch_op.create_index(batch_op.f("ix_sifre_sifirlamalar_kullanici_id"), ["kullanici_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_sifre_sifirlamalar_token_ozeti"), ["token_ozeti"], unique=True)


def downgrade() -> None:
    with op.batch_alter_table("sifre_sifirlamalar") as batch_op:
        batch_op.drop_index(batch_op.f("ix_sifre_sifirlamalar_token_ozeti"))
        batch_op.drop_index(batch_op.f("ix_sifre_sifirlamalar_kullanici_id"))
    op.drop_table("sifre_sifirlamalar")
