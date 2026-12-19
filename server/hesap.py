"""Hesap endpoint'leri: kayıt, giriş, "ben kimim" ve e-postayla şifre sıfırlama.

Cevaplardaki kullanıcı bilgisi `KullaniciBilgisi` biçimindedir; şifre özeti asla dışarı çıkmaz.
"""
import hashlib
import html
import secrets
from datetime import timedelta, timezone
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from server import eposta as eposta_servisi
from server.ayarlar import ayarlar
from server.veritabani import Kullanici, OturumAc, SifreSifirlama, simdi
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


# --- Şifre sıfırlama -----------------------------------------------------------
class SifreUnuttumIstegi(BaseModel):
    eposta: EmailStr


class SifreSifirlaIstegi(BaseModel):
    token: Annotated[str, Field(min_length=10, max_length=200)]
    sifre: Annotated[str, Field(min_length=8, max_length=128)]


def _ozet(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _utc(t):
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


@router.post("/sifre-unuttum", status_code=204)
def sifre_unuttum(istek: SifreUnuttumIstegi, arka_plan: BackgroundTasks) -> Response:
    """Kayıtlı ve aktif bir hesapsa e-postasına sıfırlama bağlantısı gönderir.

    Cevap her durumda aynıdır (204): hangi e-postaların kayıtlı olduğu bu yolla öğrenilemesin.
    E-posta arka planda gönderilir, istek SMTP'yi beklemez.
    """
    eposta = istek.eposta.strip().lower()
    a = ayarlar()
    with OturumAc() as oturum:
        k = oturum.scalars(select(Kullanici).where(Kullanici.eposta == eposta)).first()
        if k is None or not k.aktif:
            return Response(status_code=204)
        token = secrets.token_urlsafe(32)
        oturum.add(SifreSifirlama(
            kullanici_id=k.id, token_ozeti=_ozet(token),
            son_gecerlilik=simdi() + timedelta(minutes=a.sifirlama_gecerlilik_dakika),
        ))
        oturum.commit()
        ad = k.ad
    baglanti = f"{a.web_adresi.rstrip('/')}/reset-password?token={quote(token)}"
    metin = (
        f"Merhaba {ad},\n\n"
        "WattSmell hesabın için şifre sıfırlama isteği aldık. Yeni şifreni belirlemek için bağlantıyı aç:\n\n"
        f"{baglanti}\n\n"
        f"Bağlantı {a.sifirlama_gecerlilik_dakika} dakika geçerlidir ve yalnızca bir kez kullanılabilir.\n"
        "Bu isteği sen yapmadıysan bu e-postayı yok sayabilirsin; şifren değişmez.\n\nWattSmell"
    )
    arka_plan.add_task(
        eposta_servisi.gonder, eposta, "WattSmell şifre sıfırlama", metin,
        _sifirlama_html(ad, baglanti, a.sifirlama_gecerlilik_dakika),
    )
    return Response(status_code=204)


def _sifirlama_html(ad: str, baglanti: str, dakika: int) -> str:
    """E-postanın HTML hâli: "Şifremi sıfırla" düğmesi. Düğme görünmezse alttaki bağlantı kullanılır."""
    ad, adres = html.escape(ad), html.escape(baglanti, quote=True)
    return f"""<!DOCTYPE html>
<html lang="tr"><body style="margin:0;padding:24px;background:#F5F7F6;font-family:Arial,Helvetica,sans-serif;color:#0F1A14">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">
<table role="presentation" width="520" cellspacing="0" cellpadding="0" style="max-width:520px;background:#ffffff;border-radius:16px;padding:32px">
<tr><td style="font-size:18px;font-weight:bold;color:#0F7A4A;padding-bottom:20px">WattSmell</td></tr>
<tr><td style="font-size:15px;line-height:1.6">
<p style="margin:0 0 12px">Merhaba {ad},</p>
<p style="margin:0 0 24px">WattSmell hesabın için şifre sıfırlama isteği aldık. Yeni şifreni belirlemek için aşağıdaki düğmeye bas.</p>
</td></tr>
<tr><td align="center" style="padding-bottom:24px">
<a href="{adres}" style="display:inline-block;background:#0F7A4A;color:#ffffff;text-decoration:none;font-weight:bold;font-size:15px;padding:14px 28px;border-radius:12px">Şifremi sıfırla</a>
</td></tr>
<tr><td style="font-size:13px;line-height:1.6;color:#5B6660">
<p style="margin:0 0 12px">Bağlantı {dakika} dakika geçerlidir ve yalnızca bir kez kullanılabilir.
Bu isteği sen yapmadıysan bu e-postayı yok sayabilirsin; şifren değişmez.</p>
<p style="margin:0;font-size:12px;color:#8A948F">Düğme çalışmazsa bu adresi tarayıcına yapıştır:<br>
<a href="{adres}" style="color:#0F7A4A;word-break:break-all">{adres}</a></p>
</td></tr>
</table></td></tr></table></body></html>"""


@router.post("/sifre-sifirla", status_code=204)
def sifre_sifirla(istek: SifreSifirlaIstegi) -> Response:
    """Bağlantıdaki token ile yeni şifreyi kaydeder. Token tek kullanımlıktır; diğer açık bağlantılar da iptal olur."""
    with OturumAc() as oturum:
        kayit = oturum.scalars(select(SifreSifirlama).where(SifreSifirlama.token_ozeti == _ozet(istek.token))).first()
        if kayit is None or kayit.kullanildi or _utc(kayit.son_gecerlilik) < simdi():
            raise HTTPException(400, "Bağlantı geçersiz ya da süresi dolmuş. Yeniden şifre sıfırlama iste.")
        k = oturum.get(Kullanici, kayit.kullanici_id)
        if k is None or not k.aktif:
            raise HTTPException(400, "Bağlantı geçersiz ya da süresi dolmuş. Yeniden şifre sıfırlama iste.")
        k.sifre_ozeti = sifre_ozetle(istek.sifre)
        oturum.execute(
            update(SifreSifirlama).where(SifreSifirlama.kullanici_id == k.id).values(kullanildi=True)
        )
        oturum.commit()
    return Response(status_code=204)
