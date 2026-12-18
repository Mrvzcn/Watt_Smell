"""Alembic migration'ları: boş veritabanında çalışır ve eski kayıtları kaybetmeden taşır."""
from pathlib import Path

import sqlalchemy as sa
from alembic import command
from alembic.config import Config

INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def _goc(baglanti, hedef: str, asagi: bool = False) -> None:
    ayar = Config(str(INI))
    ayar.attributes["connection"] = baglanti
    (command.downgrade if asagi else command.upgrade)(ayar, hedef)


def test_0002_eski_analizleri_projelere_tasir(tmp_path):
    motor = sa.create_engine(f"sqlite:///{(tmp_path / 'eski.db').as_posix()}")
    with motor.begin() as b:
        _goc(b, "0001")
        b.execute(sa.text(
            "INSERT INTO kullanicilar (id, ad, eposta, sifre_ozeti, rol, aktif, olusturulma) "
            "VALUES (1, 'Ayşe', 'a@ornek.com', 'x', 'user', 1, '2026-12-01 10:00:00')"
        ))
        sonuc = '{"findings": [{"smell": "wakelock"}, {"smell": "wakelock"}, {"smell": "sensor"}]}'
        for kimlik, zaman in (("a_1", "2026-12-01 11:00:00"), ("a_2", "2026-12-02 11:00:00")):
            b.execute(sa.text(
                "INSERT INTO analizler (id, sahip_id, proje, olusturulma, sonuc, dosyalar, uygulanan, yok_sayilan) "
                f"VALUES ('{kimlik}', 1, 'uygulama', '{zaman}', :sonuc, '{{}}', '[]', '[]')"
            ), {"sonuc": sonuc})

        _goc(b, "head")
        projeler = b.execute(sa.text("SELECT id, sahip_id, ad FROM projeler")).all()
        assert [(p.sahip_id, p.ad) for p in projeler] == [(1, "uygulama")]
        satirlar = b.execute(sa.text(
            "SELECT id, proje_id, uyari_sayisi, koku_dagilimi FROM analizler ORDER BY id"
        )).all()
        assert [(s.id, s.proje_id, s.uyari_sayisi) for s in satirlar] == [("a_1", projeler[0].id, 3), ("a_2", projeler[0].id, 3)]
        assert '"wakelock": 2' in satirlar[0].koku_dagilimi

        # Geri alınabilir: proje adı analize geri yazılır
        _goc(b, "0001", asagi=True)
        assert b.execute(sa.text("SELECT DISTINCT proje FROM analizler")).scalars().all() == ["uygulama"]
