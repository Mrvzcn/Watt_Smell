"""projeler tablosu, analiz özetleri ve kaynak bilgisi

Analizler artık bir projeye bağlı. Önceden kaydedilmiş analizler için projeler, analizdeki
proje adından oluşturulur ve özet sayılar (uyarı sayısı, koku dağılımı) sonuçtan hesaplanır.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-19
"""
from collections import Counter

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# Veri taşıma için tabloların yalnızca gereken sütunları (modellere bağlı kalmamak için).
projeler = sa.table(
    "projeler",
    sa.column("id", sa.Integer), sa.column("sahip_id", sa.Integer), sa.column("ad", sa.String),
    sa.column("kaynak_turu", sa.String), sa.column("kaynak", sa.String), sa.column("olusturulma", sa.DateTime),
)
analizler = sa.table(
    "analizler",
    sa.column("id", sa.String), sa.column("sahip_id", sa.Integer), sa.column("proje", sa.String),
    sa.column("proje_id", sa.Integer), sa.column("olusturulma", sa.DateTime), sa.column("sonuc", sa.JSON),
    sa.column("kaynak", sa.String), sa.column("uyari_sayisi", sa.Integer), sa.column("koku_dagilimi", sa.JSON),
)


def upgrade() -> None:
    op.create_table(
        "projeler",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sahip_id", sa.Integer(), nullable=False),
        sa.Column("ad", sa.String(length=200), nullable=False),
        sa.Column("kaynak_turu", sa.String(length=10), nullable=False),
        sa.Column("kaynak", sa.String(length=300), nullable=False),
        sa.Column("olusturulma", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["sahip_id"], ["kullanicilar.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sahip_id", "ad", name="uq_projeler_sahip_ad"),
    )
    with op.batch_alter_table("projeler") as batch_op:
        batch_op.create_index(batch_op.f("ix_projeler_sahip_id"), ["sahip_id"], unique=False)

    # Yeni sütunlar önce boş olabilir; mevcut satırlar doldurulduktan sonra zorunlu yapılır.
    with op.batch_alter_table("analizler") as batch_op:
        batch_op.add_column(sa.Column("proje_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("kaynak_turu", sa.String(length=10), nullable=False, server_default="yukleme"))
        batch_op.add_column(sa.Column("kaynak", sa.String(length=300), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("diller", sa.JSON(), nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("uyari_sayisi", sa.Integer(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("koku_dagilimi", sa.JSON(), nullable=False, server_default="{}"))

    # Mevcut analizleri projelere bağla
    baglanti = op.get_bind()
    proje_kimlikleri: dict[tuple[int, str], int] = {}
    satirlar = baglanti.execute(
        sa.select(analizler.c.id, analizler.c.sahip_id, analizler.c.proje, analizler.c.olusturulma, analizler.c.sonuc)
        .order_by(analizler.c.olusturulma)
    ).all()
    for kimlik, sahip_id, proje, olusturulma, sonuc in satirlar:
        anahtar = (sahip_id, proje)
        if anahtar not in proje_kimlikleri:
            proje_kimlikleri[anahtar] = baglanti.execute(
                sa.insert(projeler)
                .values(sahip_id=sahip_id, ad=proje, kaynak_turu="yukleme", kaynak=proje, olusturulma=olusturulma)
                .returning(projeler.c.id)
            ).scalar_one()
        bulgular = (sonuc or {}).get("findings", [])
        baglanti.execute(
            sa.update(analizler)
            .where(analizler.c.id == kimlik)
            .values(
                proje_id=proje_kimlikleri[anahtar],
                kaynak=proje,
                uyari_sayisi=len(bulgular),
                koku_dagilimi=dict(Counter(b["smell"] for b in bulgular)),
            )
        )

    with op.batch_alter_table("analizler") as batch_op:
        batch_op.alter_column("proje_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_index(batch_op.f("ix_analizler_proje_id"), ["proje_id"], unique=False)
        batch_op.create_foreign_key("fk_analizler_proje_id", "projeler", ["proje_id"], ["id"], ondelete="CASCADE")
        batch_op.drop_column("proje")


def downgrade() -> None:
    with op.batch_alter_table("analizler") as batch_op:
        batch_op.add_column(sa.Column("proje", sa.String(length=200), nullable=True))
    baglanti = op.get_bind()
    baglanti.execute(
        sa.update(analizler).values(
            proje=sa.select(projeler.c.ad).where(projeler.c.id == analizler.c.proje_id).scalar_subquery()
        )
    )
    with op.batch_alter_table("analizler") as batch_op:
        batch_op.alter_column("proje", existing_type=sa.String(length=200), nullable=False)
        batch_op.drop_constraint("fk_analizler_proje_id", type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_analizler_proje_id"))
        for sutun in ("koku_dagilimi", "uyari_sayisi", "diller", "kaynak", "kaynak_turu", "proje_id"):
            batch_op.drop_column(sutun)
    with op.batch_alter_table("projeler") as batch_op:
        batch_op.drop_index(batch_op.f("ix_projeler_sahip_id"))
    op.drop_table("projeler")
