"""GitHub deposunu zip olarak indirme (Görev 18).

Yalnızca https://github.com/<kullanıcı>/<depo> biçimindeki adresler kabul edilir ve
indirme her zaman GitHub'ın kendi zip adresinden (codeload.github.com) yapılır.
Böylece kullanıcı sunucuya başka bir siteye ya da iç ağa istek attıramaz (SSRF).
"""
import re
from pathlib import Path

import httpx

from server.guvenlik import EN_BUYUK_ZIP, GuvenlikHatasi

ADRES = re.compile(
    r"^https://(?:www\.)?github\.com/"
    r"(?P<sahip>[A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/"
    r"(?P<depo>[A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$"
)
DAL = re.compile(r"^[A-Za-z0-9._/-]{1,100}$")
ZAMAN_ASIMI = 30  # saniye


def adresi_coz(url: str, dal: str) -> tuple[str, str, str]:
    """(sahip, depo, dal) döndürür. Geçersizse GuvenlikHatasi."""
    eslesme = ADRES.match(url.strip())
    if not eslesme:
        raise GuvenlikHatasi("Geçerli bir GitHub adresi girin: https://github.com/kullanici/depo")
    dal = dal.strip() or "main"
    if not DAL.match(dal) or ".." in dal or dal.startswith("/"):
        raise GuvenlikHatasi("Dal adı geçersiz.")
    return eslesme["sahip"], eslesme["depo"], dal


def indir(sahip: str, depo: str, dal: str, hedef: Path) -> None:
    """Deponun zip'ini hedef dosyaya indirir; boyut sınırını aşarsa keser."""
    adres = f"https://codeload.github.com/{sahip}/{depo}/zip/refs/heads/{dal}"
    boyut = 0
    try:
        # follow_redirects=False: GitHub bizi başka bir adrese yönlendiremez.
        with httpx.stream("GET", adres, timeout=ZAMAN_ASIMI, follow_redirects=False) as cevap:
            if cevap.status_code == 404:
                raise GuvenlikHatasi("Depo ya da dal bulunamadı (depo herkese açık olmalı).")
            if cevap.status_code != 200:
                raise GuvenlikHatasi(f"GitHub'dan indirilemedi (HTTP {cevap.status_code}).")
            with open(hedef, "wb") as yaz:
                for parca in cevap.iter_bytes():
                    boyut += len(parca)
                    if boyut > EN_BUYUK_ZIP:
                        raise GuvenlikHatasi("Depo çok büyük (en fazla 50 MB).")
                    yaz.write(parca)
    except httpx.HTTPError:
        raise GuvenlikHatasi("GitHub'a bağlanılamadı, biraz sonra tekrar deneyin.") from None
