"""Analizlerin saklandığı yer. Repository kalıbı.

Sunucunun geri kalanı yalnızca `AnalizDeposu` arayüzünü bilir; analizlerin nerede
durduğunu (veritabanı, bellek...) bilmez. Görev 21'de analizler bellekte tutuluyordu;
artık veritabanında (`VeritabaniDeposu`) duruyor, sunucu yeniden başlasa da kaybolmuyor.
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from server.veritabani import AnalizKaydi, Proje


@dataclass
class KayitliAnaliz:
    sonuc: dict                          # ortak veri biçimindeki analiz sonucu
    dosyalar: dict[str, str]             # uyarı çıkan dosyaların metni: {"app/X.kt": "..."}
    sahip_id: int                        # analizi yapan kullanıcı
    kaynak_turu: str = "yukleme"         # "yukleme" (zip / tek dosya) | "github"
    kaynak: str = ""                     # "uygulama.zip" ya da "github.com/sahip/depo · main"
    diller: list[str] = field(default_factory=list)      # taranan dosyaların dilleri: ["Java", "Kotlin"]
    uygulanan: set[str] = field(default_factory=set)     # düzeltmesi uygulanan uyarılar
    yok_sayilan: set[str] = field(default_factory=set)   # yok sayılan uyarılar

    @property
    def kimlik(self) -> str:
        return self.sonuc["analysis_id"]

    def uyari(self, uyari_id: str) -> dict | None:
        return next((u for u in self.sonuc["findings"] if u["id"] == uyari_id), None)


class AnalizDeposu(Protocol):
    def kaydet(self, analiz: KayitliAnaliz) -> None: ...
    def getir(self, kimlik: str) -> KayitliAnaliz | None: ...
    def guncelle(self, analiz: KayitliAnaliz) -> None: ...
    def son(self, sahip_id: int) -> KayitliAnaliz | None: ...


class VeritabaniDeposu:
    """Analizleri SQLAlchemy ile veritabanında saklar (geliştirmede SQLite, yayında PostgreSQL)."""

    def __init__(self, oturum_ac: sessionmaker):
        self._oturum_ac = oturum_ac

    def kaydet(self, analiz: KayitliAnaliz) -> None:
        """Analizi kaydeder. Kullanıcının bu adda projesi yoksa oluşturur, varsa ona ekler."""
        ad = analiz.sonuc["project"]
        proje_kaynagi = analiz.kaynak.split(" · ")[0]   # dal bilgisi projede değil analizde durur
        bulgular = analiz.sonuc["findings"]
        with self._oturum_ac.begin() as oturum:
            proje = oturum.scalars(select(Proje).where(Proje.sahip_id == analiz.sahip_id, Proje.ad == ad)).first()
            if proje is None:
                proje = Proje(sahip_id=analiz.sahip_id, ad=ad, kaynak_turu=analiz.kaynak_turu, kaynak=proje_kaynagi)
                oturum.add(proje)
                oturum.flush()   # proje.id'nin oluşması için
            else:
                proje.kaynak_turu, proje.kaynak = analiz.kaynak_turu, proje_kaynagi
            oturum.add(
                AnalizKaydi(
                    id=analiz.kimlik,
                    sahip_id=analiz.sahip_id,
                    proje_id=proje.id,
                    kaynak_turu=analiz.kaynak_turu,
                    kaynak=analiz.kaynak,
                    diller=analiz.diller,
                    uyari_sayisi=len(bulgular),
                    koku_dagilimi=dict(Counter(b["smell"] for b in bulgular)),
                    sonuc=analiz.sonuc,
                    dosyalar=analiz.dosyalar,
                    uygulanan=sorted(analiz.uygulanan),
                    yok_sayilan=sorted(analiz.yok_sayilan),
                )
            )

    def getir(self, kimlik: str) -> KayitliAnaliz | None:
        with self._oturum_ac() as oturum:
            kayit = oturum.get(AnalizKaydi, kimlik)
            return _alana(kayit) if kayit else None

    def guncelle(self, analiz: KayitliAnaliz) -> None:
        """Yalnızca değişebilen alanları (uygulanan, yok sayılan) yazar."""
        with self._oturum_ac.begin() as oturum:
            kayit = oturum.get(AnalizKaydi, analiz.kimlik)
            if kayit is None:
                return
            kayit.uygulanan = sorted(analiz.uygulanan)
            kayit.yok_sayilan = sorted(analiz.yok_sayilan)

    def son(self, sahip_id: int) -> KayitliAnaliz | None:
        with self._oturum_ac() as oturum:
            kayit = oturum.scalars(
                select(AnalizKaydi)
                .where(AnalizKaydi.sahip_id == sahip_id)
                .order_by(AnalizKaydi.olusturulma.desc())
                .limit(1)
            ).first()
            return _alana(kayit) if kayit else None


def _alana(kayit: AnalizKaydi) -> KayitliAnaliz:
    return KayitliAnaliz(
        sonuc=kayit.sonuc,
        dosyalar=kayit.dosyalar,
        sahip_id=kayit.sahip_id,
        kaynak_turu=kayit.kaynak_turu,
        kaynak=kayit.kaynak,
        diller=list(kayit.diller or []),
        uygulanan=set(kayit.uygulanan or []),
        yok_sayilan=set(kayit.yok_sayilan or []),
    )
