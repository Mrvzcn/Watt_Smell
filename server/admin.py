"""Admin uç noktaları (webde: admin Dashboard'u, Kullanıcılar ve Geri Bildirimler sayfaları).

Hepsi `admin_gerekli` ile korunur: admin olmayan 403 alır.

- Genel bakış: kullanıcı / analiz sayısı, yanlış alarm oranı, memnuniyet, kural başına isabet ve yanlış nedenleri
- Geri bildirimler: tek tek oylar (kim, hangi projede, hangi kural, dosya:satır, doğru/yanlış, neden, açıklama)
- Değerlendirmeler: yıldızlar ve yorumlar
- Kullanıcılar: liste, yeni hesap / admin ekleme, rol değiştirme, hesabı devre dışı bırakma
"""
from collections import Counter
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from engine.kurallar import TUM_KURALLAR
from server.geri_bildirim import NEDENLER, Neden, Oy
from server.hesap import KayitIstegi
from server.veritabani import AnalizKaydi, GeriBildirim, Kullanici, OturumAc, Proje, Puan
from server.yetki import admin_gerekli, sifre_ozetle

router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(admin_gerekli)])

LISTE_SINIRI = 200   # tablolarda en fazla bu kadar satır (en yeniler)


def _utc(t: datetime | None) -> datetime | None:
    if t is None:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


# --- Genel bakış -------------------------------------------------------------
class KuralIsabeti(BaseModel):
    koku: str
    dogruluk: float | None      # doğru oyları / tüm oylar; oy yoksa None
    oy_sayisi: int
    nedenler: dict[str, int]    # yanlış oylarının nedenlere dağılımı (+ "belirtilmedi")


class AdminOzeti(BaseModel):
    kullanici_sayisi: int
    analiz_sayisi: int
    yanlis_alarm_orani: float | None
    memnuniyet: float | None    # ortalama yıldız
    puan_sayisi: int
    kural_isabeti: list[KuralIsabeti]


@router.get("/ozet")
def ozet() -> AdminOzeti:
    with OturumAc() as oturum:
        kullanici_sayisi = oturum.scalar(select(func.count()).select_from(Kullanici))
        analiz_sayisi = oturum.scalar(select(func.count()).select_from(AnalizKaydi))
        puan_sayisi, ortalama = oturum.execute(select(func.count(), func.avg(Puan.yildiz))).one()
        oylar = oturum.execute(select(GeriBildirim.koku, GeriBildirim.oy, GeriBildirim.neden)).all()

    kurallar = []
    for koku in (k.koku for k in TUM_KURALLAR):
        bu = [o for o in oylar if o.koku == koku]
        dogru = sum(1 for o in bu if o.oy == "up")
        nedenler = Counter(o.neden or "belirtilmedi" for o in bu if o.oy == "down")
        kurallar.append(KuralIsabeti(
            koku=koku, dogruluk=dogru / len(bu) if bu else None, oy_sayisi=len(bu),
            nedenler={n: nedenler.get(n, 0) for n in (*NEDENLER, "belirtilmedi")},
        ))
    yanlis = sum(1 for o in oylar if o.oy == "down")
    return AdminOzeti(
        kullanici_sayisi=kullanici_sayisi, analiz_sayisi=analiz_sayisi,
        yanlis_alarm_orani=yanlis / len(oylar) if oylar else None,
        memnuniyet=float(ortalama) if ortalama is not None else None, puan_sayisi=puan_sayisi,
        kural_isabeti=kurallar,
    )


# --- Geri bildirimler ve değerlendirmeler -------------------------------------
class AdminGeriBildirimi(BaseModel):
    analiz_id: str
    uyari_id: str
    tarih: datetime
    kullanici: str
    eposta: str
    proje: str
    koku: str
    kural: str
    dosya: str
    satir: int
    oy: Oy
    neden: Neden | None
    aciklama: str


@router.get("/geri-bildirimler")
def geri_bildirimler(koku: str | None = None, oy: Oy | None = None) -> list[AdminGeriBildirimi]:
    """Oylar, en yeni başta (en fazla 200). `koku` ve `oy` ile süzülebilir."""
    sorgu = (
        select(GeriBildirim, Kullanici.ad, Kullanici.eposta, Proje.ad.label("proje"))
        .join(Kullanici, Kullanici.id == GeriBildirim.kullanici_id)
        .join(AnalizKaydi, AnalizKaydi.id == GeriBildirim.analiz_id)
        .join(Proje, Proje.id == AnalizKaydi.proje_id)
        .order_by(GeriBildirim.tarih.desc())
        .limit(LISTE_SINIRI)
    )
    if koku:
        sorgu = sorgu.where(GeriBildirim.koku == koku)
    if oy:
        sorgu = sorgu.where(GeriBildirim.oy == oy)
    with OturumAc() as oturum:
        return [
            AdminGeriBildirimi(
                analiz_id=g.analiz_id, uyari_id=g.uyari_id, tarih=_utc(g.tarih), kullanici=ad, eposta=eposta,
                proje=proje, koku=g.koku, kural=g.kural, dosya=g.dosya, satir=g.satir, oy=g.oy,
                neden=g.neden, aciklama=g.aciklama,
            )
            for g, ad, eposta, proje in oturum.execute(sorgu)
        ]


class AdminDegerlendirmesi(BaseModel):
    analiz_id: str
    tarih: datetime
    kullanici: str
    eposta: str
    proje: str
    yildiz: int
    yorum: str


@router.get("/degerlendirmeler")
def degerlendirmeler() -> list[AdminDegerlendirmesi]:
    """Analiz puanları ve yorumlar, en yeni başta (en fazla 200)."""
    sorgu = (
        select(Puan, Kullanici.ad, Kullanici.eposta, Proje.ad.label("proje"))
        .join(Kullanici, Kullanici.id == Puan.kullanici_id)
        .join(AnalizKaydi, AnalizKaydi.id == Puan.analiz_id)
        .join(Proje, Proje.id == AnalizKaydi.proje_id)
        .order_by(Puan.tarih.desc())
        .limit(LISTE_SINIRI)
    )
    with OturumAc() as oturum:
        return [
            AdminDegerlendirmesi(
                analiz_id=p.analiz_id, tarih=_utc(p.tarih), kullanici=ad, eposta=eposta, proje=proje,
                yildiz=p.yildiz, yorum=p.yorum,
            )
            for p, ad, eposta, proje in oturum.execute(sorgu)
        ]


# --- Kullanıcılar ------------------------------------------------------------
class AdminKullanicisi(BaseModel):
    id: int
    ad: str
    eposta: str
    rol: str
    aktif: bool
    proje_sayisi: int
    analiz_sayisi: int
    olusturulma: datetime
    son_giris: datetime | None


class KullaniciGuncelleme(BaseModel):
    rol: str | None = None      # "user" | "admin"
    aktif: bool | None = None


def _kullanicilar(oturum) -> list[AdminKullanicisi]:
    proje = dict(oturum.execute(select(Proje.sahip_id, func.count()).group_by(Proje.sahip_id)).all())
    analiz = dict(oturum.execute(select(AnalizKaydi.sahip_id, func.count()).group_by(AnalizKaydi.sahip_id)).all())
    return [
        AdminKullanicisi(
            id=k.id, ad=k.ad, eposta=k.eposta, rol=k.rol, aktif=k.aktif,
            proje_sayisi=proje.get(k.id, 0), analiz_sayisi=analiz.get(k.id, 0),
            olusturulma=_utc(k.olusturulma), son_giris=_utc(k.son_giris),
        )
        for k in oturum.scalars(select(Kullanici).order_by(Kullanici.olusturulma))
    ]


@router.get("/kullanicilar")
def kullanicilar() -> list[AdminKullanicisi]:
    with OturumAc() as oturum:
        return _kullanicilar(oturum)


class YeniKullanici(KayitIstegi):
    """Admin'in açtığı hesap: kayıt formundaki alanlar + rol. Şifre geçicidir, kişiye iletilir."""
    rol: Literal["user", "admin"] = "user"


@router.post("/kullanicilar", status_code=201)
def kullanici_ekle(istek: YeniKullanici) -> AdminKullanicisi:
    """Yeni hesap açar (admin dahil). Aynı e-posta varsa 409."""
    eposta = istek.eposta.strip().lower()
    with OturumAc() as oturum:
        k = Kullanici(ad=istek.ad, eposta=eposta, sifre_ozeti=sifre_ozetle(istek.sifre), rol=istek.rol)
        oturum.add(k)
        try:
            oturum.commit()
        except IntegrityError:
            raise HTTPException(409, "Bu e-posta ile kayıtlı bir hesap var.") from None
        return next(u for u in _kullanicilar(oturum) if u.id == k.id)


@router.patch("/kullanicilar/{kullanici_id}")
def kullanici_guncelle(
    kullanici_id: int, istek: KullaniciGuncelleme, ben: Kullanici = Depends(admin_gerekli)
) -> AdminKullanicisi:
    """Rolü değiştirir ya da hesabı devre dışı bırakır / açar.

    Admin kendi rolünü ve durumunu değiştiremez; son aktif admin de kaldırılamaz (sistem yöneticisiz kalmasın).
    """
    if istek.rol is not None and istek.rol not in ("user", "admin"):
        raise HTTPException(422, "Rol 'user' ya da 'admin' olmalı.")
    if kullanici_id == ben.id:
        raise HTTPException(400, "Kendi rolünü ya da durumunu değiştiremezsin.")
    with OturumAc() as oturum:
        k = oturum.get(Kullanici, kullanici_id)
        if k is None:
            raise HTTPException(404, "Kullanıcı bulunamadı.")
        admin_kalkiyor = k.rol == "admin" and k.aktif and (istek.rol == "user" or istek.aktif is False)
        if admin_kalkiyor:
            aktif_admin = oturum.scalar(
                select(func.count()).select_from(Kullanici).where(Kullanici.rol == "admin", Kullanici.aktif.is_(True))
            )
            if aktif_admin <= 1:
                raise HTTPException(400, "Son aktif admin kaldırılamaz.")
        if istek.rol is not None:
            k.rol = istek.rol
        if istek.aktif is not None:
            k.aktif = istek.aktif
        oturum.commit()
        return next(u for u in _kullanicilar(oturum) if u.id == kullanici_id)
