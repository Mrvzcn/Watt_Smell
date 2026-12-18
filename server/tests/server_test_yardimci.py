"""Sunucu testlerinde ortak kullanılan yardımcılar."""
from server.veritabani import Kullanici, OturumAc
from server.yetki import sifre_ozetle

TEST_SIFRESI = "test-sifresi-123"


def kullanici_ekle(eposta: str, rol: str = "user", ad: str = "Test", aktif: bool = True) -> Kullanici:
    with OturumAc.begin() as oturum:
        k = Kullanici(ad=ad, eposta=eposta, sifre_ozeti=sifre_ozetle(TEST_SIFRESI), rol=rol, aktif=aktif)
        oturum.add(k)
    return k
