"""Listeler ve pano için özet sorgular (Projelerim, Analiz Geçmişi, Dashboard).

Bu sorgular yalnızca okur ve büyük sütunları (sonuç JSON'u, dosya metinleri) hiç yüklemez;
gereken sayılar analiz kaydedilirken ayrıca tutulur (uyari_sayisi, koku_dagilimi).

Tanımlar:
- Analiz sırası: projenin kaçıncı analizi olduğu (#1, #2...). Geçmiş grafiğinde sürüm yerine kullanılır.
- Açık koku: projenin EN SON analizindeki uyarılardan düzeltilmemiş ve yok sayılmamış olanlar.
- Pano sayıları da her projenin son analizine göre hesaplanır (projenin bugünkü durumu);
  "Tamamlanan analiz" ise yapılan tüm analizlerin sayısıdır.
"""
from collections import Counter
from datetime import datetime, timezone

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from engine.kurallar import TUM_KURALLAR
from server.geri_bildirim import Isabet
from server.veritabani import AnalizKaydi, Proje

SON_ANALIZ_SAYISI = 5


class AnalizOzeti(BaseModel):
    id: str
    proje: str
    sira: int               # projenin kaçıncı analizi
    kaynak_turu: str        # "yukleme" | "github"
    kaynak: str
    tarih: datetime
    uyari_sayisi: int
    duzeltilen: int


class ProjeOzeti(BaseModel):
    id: int
    ad: str
    kaynak_turu: str
    kaynak: str
    diller: list[str]
    analiz_sayisi: int
    acik_koku: int
    son_analiz_tarihi: datetime | None
    son_analiz_id: str | None


class Pano(BaseModel):
    proje_sayisi: int
    bu_ay_proje: int
    analiz_sayisi: int
    bu_ay_analiz: int
    koku_sayisi: int
    duzeltilen: int
    dagilim: dict[str, int]
    son_analizler: list[AnalizOzeti]
    dogruluk: float | None      # tüm kullanıcıların oylarına göre uyarı doğruluğu (0–1); oy yoksa None
    geri_bildirim_sayisi: int


# Yalnızca küçük sütunlar okunur
_SUTUNLAR = (
    AnalizKaydi.id, AnalizKaydi.proje_id, AnalizKaydi.olusturulma, AnalizKaydi.kaynak_turu, AnalizKaydi.kaynak,
    AnalizKaydi.diller, AnalizKaydi.uyari_sayisi, AnalizKaydi.koku_dagilimi, AnalizKaydi.uygulanan,
    AnalizKaydi.yok_sayilan,
)


def _utc(t: datetime) -> datetime:
    # SQLite saat dilimini saklamaz; okunan zamanlar UTC'dir.
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _veriler(oturum: Session, sahip_id: int):
    """Kullanıcının projeleri ve her projenin analizleri (eskiden yeniye)."""
    projeler = {p.id: p for p in oturum.scalars(select(Proje).where(Proje.sahip_id == sahip_id))}
    analizler: dict[int, list] = {pid: [] for pid in projeler}
    for satir in oturum.execute(
        select(*_SUTUNLAR).where(AnalizKaydi.sahip_id == sahip_id).order_by(AnalizKaydi.olusturulma, AnalizKaydi.id)
    ):
        analizler[satir.proje_id].append(satir)
    return projeler, analizler


def _ozet(satir, proje_adi: str, sira: int) -> AnalizOzeti:
    return AnalizOzeti(
        id=satir.id, proje=proje_adi, sira=sira, kaynak_turu=satir.kaynak_turu, kaynak=satir.kaynak,
        tarih=_utc(satir.olusturulma), uyari_sayisi=satir.uyari_sayisi, duzeltilen=len(satir.uygulanan or []),
    )


def _acik_koku(satir) -> int:
    kapanan = set(satir.uygulanan or []) | set(satir.yok_sayilan or [])
    return max(satir.uyari_sayisi - len(kapanan), 0)


def projeler(oturum: Session, sahip_id: int) -> list[ProjeOzeti]:
    """Son analizi en yeni olan proje başta."""
    projeler_, analizler = _veriler(oturum, sahip_id)
    sonuc = []
    for pid, proje in projeler_.items():
        liste = analizler[pid]
        son = liste[-1] if liste else None
        diller = sorted({d for a in liste for d in (a.diller or [])})
        sonuc.append(ProjeOzeti(
            id=pid, ad=proje.ad, kaynak_turu=proje.kaynak_turu, kaynak=proje.kaynak, diller=diller,
            analiz_sayisi=len(liste), acik_koku=_acik_koku(son) if son else 0,
            son_analiz_tarihi=_utc(son.olusturulma) if son else None, son_analiz_id=son.id if son else None,
        ))
    sonuc.sort(key=lambda p: p.son_analiz_tarihi or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return sonuc


def analizler(oturum: Session, sahip_id: int, proje_adi: str | None = None) -> list[AnalizOzeti]:
    """Analizler, en yeni başta. `proje_adi` verilirse yalnızca o projeninkiler."""
    projeler_, analizler_ = _veriler(oturum, sahip_id)
    sonuc = [
        _ozet(satir, projeler_[pid].ad, sira)
        for pid, liste in analizler_.items()
        if proje_adi is None or projeler_[pid].ad == proje_adi
        for sira, satir in enumerate(liste, start=1)
    ]
    sonuc.sort(key=lambda a: (a.tarih, a.id), reverse=True)
    return sonuc


def pano(oturum: Session, sahip_id: int, simdi: datetime, isabet: Isabet) -> Pano:
    projeler_, analizler_ = _veriler(oturum, sahip_id)
    ay_basi = simdi.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    sonlar = [liste[-1] for liste in analizler_.values() if liste]
    hepsi = [a for liste in analizler_.values() for a in liste]
    dagilim: Counter[str] = Counter()
    for son in sonlar:
        dagilim.update(son.koku_dagilimi or {})
    return Pano(
        proje_sayisi=len(projeler_),
        bu_ay_proje=sum(1 for p in projeler_.values() if _utc(p.olusturulma) >= ay_basi),
        analiz_sayisi=len(hepsi),
        bu_ay_analiz=sum(1 for a in hepsi if _utc(a.olusturulma) >= ay_basi),
        koku_sayisi=sum(s.uyari_sayisi for s in sonlar),
        duzeltilen=sum(len(s.uygulanan or []) for s in sonlar),
        dagilim={k.koku: dagilim.get(k.koku, 0) for k in TUM_KURALLAR},
        son_analizler=analizler(oturum, sahip_id)[:SON_ANALIZ_SAYISI],
        dogruluk=isabet.dogruluk,
        geri_bildirim_sayisi=isabet.oy_sayisi,
    )
