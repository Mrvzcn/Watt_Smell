"""kullanicilar ve analizler

Revision ID: 0001
Revises: -
Create Date: 2026-12-18
"""
import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Alembic --autogenerate ile üretildi, elle kontrol edildi.
    op.create_table('kullanicilar',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('ad', sa.String(length=100), nullable=False),
    sa.Column('eposta', sa.String(length=254), nullable=False),
    sa.Column('sifre_ozeti', sa.String(length=255), nullable=False),
    sa.Column('rol', sa.String(length=10), nullable=False),
    sa.Column('aktif', sa.Boolean(), nullable=False),
    sa.Column('olusturulma', sa.DateTime(timezone=True), nullable=False),
    sa.Column('son_giris', sa.DateTime(timezone=True), nullable=True),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('kullanicilar', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_kullanicilar_eposta'), ['eposta'], unique=True)

    op.create_table('analizler',
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('sahip_id', sa.Integer(), nullable=False),
    sa.Column('proje', sa.String(length=200), nullable=False),
    sa.Column('olusturulma', sa.DateTime(timezone=True), nullable=False),
    sa.Column('sonuc', sa.JSON(), nullable=False),
    sa.Column('dosyalar', sa.JSON(), nullable=False),
    sa.Column('uygulanan', sa.JSON(), nullable=False),
    sa.Column('yok_sayilan', sa.JSON(), nullable=False),
    sa.ForeignKeyConstraint(['sahip_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('analizler', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_analizler_olusturulma'), ['olusturulma'], unique=False)
        batch_op.create_index(batch_op.f('ix_analizler_sahip_id'), ['sahip_id'], unique=False)



def downgrade() -> None:
    # Alembic --autogenerate ile üretildi, elle kontrol edildi.
    with op.batch_alter_table('analizler', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_analizler_sahip_id'))
        batch_op.drop_index(batch_op.f('ix_analizler_olusturulma'))

    op.drop_table('analizler')
    with op.batch_alter_table('kullanicilar', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_kullanicilar_eposta'))

    op.drop_table('kullanicilar')
