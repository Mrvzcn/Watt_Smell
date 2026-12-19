""""Neden yanlış?" bilgisi ve uyarının yeri (geri_bildirimler)

Yanlış alarm oylarına neden ve açıklama eklenir. Admin panelinde uyarının dosyası ve satırı
gösterilebilsin diye bunlar oyla birlikte saklanır; eski oylar için analiz sonucundan doldurulur.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-19
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

geri_bildirimler = sa.table(
    "geri_bildirimler",
    sa.column("analiz_id", sa.String), sa.column("uyari_id", sa.String),
    sa.column("dosya", sa.String), sa.column("satir", sa.Integer),
)
analizler = sa.table("analizler", sa.column("id", sa.String), sa.column("sonuc", sa.JSON))


def upgrade() -> None:
    with op.batch_alter_table("geri_bildirimler") as batch_op:
        batch_op.add_column(sa.Column("dosya", sa.String(length=500), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("satir", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("neden", sa.String(length=20), nullable=True))
        batch_op.add_column(sa.Column("aciklama", sa.Text(), nullable=False, server_default=""))

    baglanti = op.get_bind()
    oylar = baglanti.execute(sa.select(geri_bildirimler.c.analiz_id, geri_bildirimler.c.uyari_id)).all()
    sonuclar: dict[str, dict] = {}
    for analiz_id, uyari_id in oylar:
        if analiz_id not in sonuclar:
            sonuclar[analiz_id] = baglanti.execute(
                sa.select(analizler.c.sonuc).where(analizler.c.id == analiz_id)
            ).scalar_one_or_none() or {}
        uyari = next((u for u in sonuclar[analiz_id].get("findings", []) if u.get("id") == uyari_id), None)
        if uyari:
            baglanti.execute(
                sa.update(geri_bildirimler)
                .where(geri_bildirimler.c.analiz_id == analiz_id, geri_bildirimler.c.uyari_id == uyari_id)
                .values(dosya=uyari.get("file", ""), satir=uyari.get("line", 0))
            )


def downgrade() -> None:
    with op.batch_alter_table("geri_bildirimler") as batch_op:
        for sutun in ("aciklama", "neden", "satir", "dosya"):
            batch_op.drop_column(sutun)
