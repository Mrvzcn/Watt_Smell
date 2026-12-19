"""Kimlik doğrulama: şifre özetleme, JWT üretme / doğrulama ve FastAPI bağımlılıkları.

Akış:
1. Kullanıcı e-posta ve şifreyle giriş yapar; sunucu şifreyi veritabanındaki özetle karşılaştırır.
2. Doğruysa imzalı bir JWT üretir ve web arayüzüne verir.
3. Web arayüzü sonraki her istekte bu token'ı `Authorization: Bearer <token>` başlığıyla gönderir.
4. `gecerli_kullanici` imzayı ve süreyi kontrol eder, kullanıcıyı veritabanından okur.

Rol bilgisi token'dan değil veritabanından okunur: admin birinin rolünü değiştirince
etkisi hemen görülür. Token'ı değiştirmeye çalışan biri imzayı bozar ve reddedilir.
"""
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from server.ayarlar import ayarlar
from server.veritabani import Kullanici, OturumAc, simdi

ALGORITMA = "HS256"

# Argon2: şifre özetlemede bugün önerilen yöntem. Özet tek yönlüdür, şifre geri elde edilemez.
_ozetleyici = PasswordHash.recommended()
# Kullanıcı yokken de aynı sürede cevap vermek için (e-posta tahminini zorlaştırır).
_SAHTE_OZET = _ozetleyici.hash("wattsmell-sahte-sifre")

_bearer = HTTPBearer(auto_error=False, description="Giriş yapınca alınan token")


def sifre_ozetle(sifre: str) -> str:
    return _ozetleyici.hash(sifre)


def sifre_dogru_mu(sifre: str, ozet: str | None) -> bool:
    if ozet is None:
        _ozetleyici.verify(sifre, _SAHTE_OZET)
        return False
    return _ozetleyici.verify(sifre, ozet)


def token_uret(kullanici_id: int) -> str:
    a = ayarlar()
    simdiki = simdi()
    yuk = {"sub": str(kullanici_id), "iat": simdiki, "exp": simdiki + timedelta(minutes=a.jwt_gecerlilik_dakika)}
    return jwt.encode(yuk, a.jwt_gizli_anahtar, algorithm=ALGORITMA)


def _yetkisiz(mesaj: str) -> HTTPException:
    return HTTPException(401, mesaj, headers={"WWW-Authenticate": "Bearer"})


def gecerli_kullanici(kimlik: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> Kullanici:
    """Giriş yapmış kullanıcıyı döndürür; yoksa 401. Endpoint'lere `Depends` ile eklenir."""
    if kimlik is None:
        raise _yetkisiz("Bu işlem için giriş yapmalısınız.")
    try:
        yuk = jwt.decode(kimlik.credentials, ayarlar().jwt_gizli_anahtar, algorithms=[ALGORITMA])
        kullanici_id = int(yuk["sub"])
    except jwt.ExpiredSignatureError:
        raise _yetkisiz("Oturumunuzun süresi doldu, tekrar giriş yapın.") from None
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise _yetkisiz("Geçersiz oturum, tekrar giriş yapın.") from None

    with OturumAc() as oturum:
        kullanici = oturum.get(Kullanici, kullanici_id)
    if kullanici is None or not kullanici.aktif:
        raise _yetkisiz("Hesap bulunamadı ya da devre dışı.")
    return kullanici


def admin_gerekli(kullanici: Kullanici = Depends(gecerli_kullanici)) -> Kullanici:
    """Yalnızca admin rolündeki kullanıcıların girebileceği endpoint'ler için."""
    if kullanici.rol != "admin":
        raise HTTPException(403, "Bu işlem için admin yetkisi gerekiyor.")
    return kullanici
