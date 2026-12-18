"""Hesap endpoint'leri: kayıt, giriş ve "ben kimim".

Cevaplardaki kullanıcı bilgisi `KullaniciBilgisi` biçimindedir; şifre özeti asla dışarı çıkmaz.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from server.veritabani import Kullanici, OturumAc, simdi
from server.yetki import gecerli_kullanici, sifre_dogru_mu, sifre_ozetle, token_uret

router = APIRouter(prefix="/api/hesap", tags=["Hesap"])


class KayitIstegi(BaseModel):
    ad: Annotated[str, Field(min_length=2, max_length=100)]
    eposta: EmailStr
    sifre: Annotated[str, Field(min_length=8, max_length=128)]

    @field_validator("ad")
    @classmethod
    def _ad_temizle(cls, deger: str) -> str:
        deger = deger.strip()
        if len(deger) < 2:
            raise ValueError("Ad en az 2 karakter olmalı.")
        return deger


class GirisIstegi(BaseModel):
    eposta: EmailStr
    sifre: Annotated[str, Field(min_length=1, max_length=128)]


class KullaniciBilgisi(BaseModel):
    id: int
    ad: str
    eposta: str
    rol: str

    @classmethod
    def modelden(cls, k: Kullanici) -> "KullaniciBilgisi":
        return cls(id=k.id, ad=k.ad, eposta=k.eposta, rol=k.rol)


class OturumCevabi(BaseModel):
    token: str
    kullanici: KullaniciBilgisi


def _oturum(k: Kullanici) -> OturumCevabi:
    return OturumCevabi(token=token_uret(k.id), kullanici=KullaniciBilgisi.modelden(k))


@router.post("/kayit", status_code=201)
def kayit(istek: KayitIstegi) -> OturumCevabi:
    """Yeni hesap açar ve oturum başlatır. Yeni hesaplar her zaman "user" rolündedir."""
    eposta = istek.eposta.strip().lower()
    with OturumAc() as oturum:
        kullanici = Kullanici(ad=istek.ad, eposta=eposta, sifre_ozeti=sifre_ozetle(istek.sifre), rol="user", son_giris=simdi())
        oturum.add(kullanici)
        try:
            oturum.commit()
        except IntegrityError:
            raise HTTPException(409, "Bu e-posta ile kayıtlı bir hesap var.") from None
        return _oturum(kullanici)


@router.post("/giris")
def giris(istek: GirisIstegi) -> OturumCevabi:
    eposta = istek.eposta.strip().lower()
    with OturumAc() as oturum:
        kullanici = oturum.scalars(select(Kullanici).where(Kullanici.eposta == eposta)).first()
        # E-posta mı şifre mi yanlış, söylemiyoruz: hangi e-postaların kayıtlı olduğu öğrenilemesin.
        if not sifre_dogru_mu(istek.sifre, kullanici.sifre_ozeti if kullanici else None):
            raise HTTPException(401, "E-posta ya da şifre yanlış.")
        if not kullanici.aktif:
            raise HTTPException(403, "Bu hesap devre dışı bırakılmış.")
        kullanici.son_giris = simdi()
        oturum.commit()
        return _oturum(kullanici)


@router.get("/ben")
def ben(kullanici: Kullanici = Depends(gecerli_kullanici)) -> KullaniciBilgisi:
    """Token'ın sahibi olan kullanıcı. Web arayüzü sayfa yenilenince oturumu bununla doğrular."""
    return KullaniciBilgisi.modelden(kullanici)
