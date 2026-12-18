"""geri bildirim ("Doğru mu?" oyları) ve analiz puanları

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-19
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Alembic --autogenerate ile üretildi, elle kontrol edildi.
    op.create_table('geri_bildirimler',
    sa.Column('analiz_id', sa.String(length=32), nullable=False),
    sa.Column('uyari_id', sa.String(length=16), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('oy', sa.String(length=4), nullable=False),
    sa.Column('koku', sa.String(length=20), nullable=False),
    sa.Column('kural', sa.String(length=100), nullable=False),
    sa.Column('tarih', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("oy IN ('up', 'down')", name='ck_geri_bildirimler_oy'),
    sa.ForeignKeyConstraint(['analiz_id'], ['analizler.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('analiz_id', 'uyari_id')
    )
    with op.batch_alter_table('geri_bildirimler', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_geri_bildirimler_koku'), ['koku'], unique=False)
        batch_op.create_index(batch_op.f('ix_geri_bildirimler_kullanici_id'), ['kullanici_id'], unique=False)

    op.create_table('puanlar',
    sa.Column('analiz_id', sa.String(length=32), nullable=False),
    sa.Column('kullanici_id', sa.Integer(), nullable=False),
    sa.Column('yildiz', sa.Integer(), nullable=False),
    sa.Column('yorum', sa.Text(), nullable=False),
    sa.Column('tarih', sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint('yildiz BETWEEN 1 AND 5', name='ck_puanlar_yildiz'),
    sa.ForeignKeyConstraint(['analiz_id'], ['analizler.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['kullanici_id'], ['kullanicilar.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('analiz_id')
    )
    with op.batch_alter_table('puanlar', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_puanlar_kullanici_id'), ['kullanici_id'], unique=False)



def downgrade() -> None:
    # Alembic --autogenerate ile üretildi, elle kontrol edildi.
    with op.batch_alter_table('puanlar', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_puanlar_kullanici_id'))

    op.drop_table('puanlar')
    with op.batch_alter_table('geri_bildirimler', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_geri_bildirimler_kullanici_id'))
        batch_op.drop_index(batch_op.f('ix_geri_bildirimler_koku'))

    op.drop_table('geri_bildirimler')
