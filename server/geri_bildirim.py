"""Geri bildirim ("Doğru mu?" oyları) ve analiz puanları.

Oylar, kuralların gerçek projelerdeki isabetini ölçmek için toplanır: "up" uyarının doğru
olduğunu, "down" yanlış alarm olduğunu söyler. Uyarı doğruluğu = up / (up + down).
"""
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from server.veritabani import GeriBildirim, Puan, simdi

Oy = Literal["up", "down"]
# "Neden yanlış?" seçenekleri (web/src/domain/feedback.ts ile aynı)
Neden = Literal["baska_yerde", "bilincli", "yanlis_okuma", "diger"]
NEDENLER: tuple[str, ...] = Neden.__args__


class OyIstegi(BaseModel):
    oy: Oy
    # Yalnızca "down" oylarında anlamlıdır; "up" oylarında yok sayılır.
    neden: Neden | None = None
    aciklama: str = Field(default="", max_length=500)


class YanlisDetayi(BaseModel):
    neden: Neden | None
    aciklama: str


class PuanIstegi(BaseModel):
    yildiz: int = Field(ge=1, le=5)
    yorum: str = Field(default="", max_length=1000)


class PuanBilgisi(BaseModel):
    yildiz: int
    yorum: str


class AnalizGeriBildirimi(BaseModel):
    oylar: dict[str, Oy]                    # {"f1": "up", "f3": "down"}
    nedenler: dict[str, YanlisDetayi]       # yalnızca "down" oyları: {"f3": {"neden": "bilincli", "aciklama": "..."}}
    puan: PuanBilgisi | None


class Isabet(BaseModel):
    dogruluk: float | None        # 0–1; hiç oy yoksa None
    oy_sayisi: int


def oy_ver(oturum: Session, analiz_id: str, uyari: dict, kullanici_id: int, istek: OyIstegi | None) -> None:
    """Oyu kaydeder ya da değiştirir; `istek` None ise oyu geri alır."""
    kayit = oturum.get(GeriBildirim, (analiz_id, uyari["id"]))
    if istek is None:
        if kayit is not None:
            oturum.delete(kayit)
        oturum.commit()
        return
    yanlis = istek.oy == "down"
    neden = istek.neden if yanlis else None
    aciklama = istek.aciklama.strip() if yanlis else ""
    if kayit is None:
        oturum.add(GeriBildirim(
            analiz_id=analiz_id, uyari_id=uyari["id"], kullanici_id=kullanici_id, oy=istek.oy,
            koku=uyari["smell"], kural=uyari["rule_id"], dosya=uyari["file"], satir=uyari["line"],
            neden=neden, aciklama=aciklama,
        ))
    else:
        kayit.oy, kayit.neden, kayit.aciklama, kayit.tarih = istek.oy, neden, aciklama, simdi()
    oturum.commit()


def puan_ver(oturum: Session, analiz_id: str, kullanici_id: int, istek: PuanIstegi) -> None:
    kayit = oturum.get(Puan, analiz_id)
    if kayit is None:
        oturum.add(Puan(analiz_id=analiz_id, kullanici_id=kullanici_id, yildiz=istek.yildiz, yorum=istek.yorum.strip()))
    else:
        kayit.yildiz, kayit.yorum, kayit.tarih = istek.yildiz, istek.yorum.strip(), simdi()
    oturum.commit()


def analizin(oturum: Session, analiz_id: str) -> AnalizGeriBildirimi:
    kayitlar = list(oturum.scalars(select(GeriBildirim).where(GeriBildirim.analiz_id == analiz_id)))
    puan = oturum.get(Puan, analiz_id)
    return AnalizGeriBildirimi(
        oylar={g.uyari_id: g.oy for g in kayitlar},
        nedenler={g.uyari_id: YanlisDetayi(neden=g.neden, aciklama=g.aciklama) for g in kayitlar if g.oy == "down"},
        puan=PuanBilgisi(yildiz=puan.yildiz, yorum=puan.yorum) if puan else None,
    )


def isabet(oturum: Session, koku: str | None = None) -> Isabet:
    """Tüm kullanıcıların oylarına göre uyarı doğruluğu (aracın isabeti). `koku` verilirse yalnızca o kural."""
    sorgu = select(func.count(), func.sum(case((GeriBildirim.oy == "up", 1), else_=0)))
    if koku is not None:
        sorgu = sorgu.where(GeriBildirim.koku == koku)
    toplam, dogru = oturum.execute(sorgu).one()
    return Isabet(dogruluk=(dogru or 0) / toplam if toplam else None, oy_sayisi=toplam)
