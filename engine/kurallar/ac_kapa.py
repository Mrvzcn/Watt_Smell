"""Konum ve sensör kurallarının ortak tabanı: "açılmış ama kapatılmamış dinleyici".

Konum ve sensör kokuları aynı kalıptadır:
    yonetici.ac(..., dinleyici, ...)      ->  requestLocationUpdates / registerListener
    yonetici.kapat(dinleyici)             ->  removeUpdates / unregisterListener

Bir açma çağrısı için, aynı dinleyiciyle yapılmış bir kapatma çağrısı dosyada hiç
yoksa bulgu üretilir. Dinleyici, açma çağrısının argümanlarındaki adlarla kapatma
çağrısının ilk argümanının eşleşmesine bakılarak bulunur (`this` dahil).

Alt sınıflar yalnızca metot adlarını, mesajları ve "bilinçli olabilir" ipucunu
belirler (Template Method). Kuralın kendisi yine bir Strategy'dir (KokuKurali).
"""
import re

from engine.bulgu import Bulgu
from engine.kurallar.temel import KokuKurali
from engine.parser import Cagri, KodDosyasi, ifadesi


def _ad(metin: str) -> str:
    """Bir argümanın yalın adı: "this.dinleyici" -> "dinleyici", "this" -> "this".
    Çağrı ya da ifade olan argümanlar (örn. Looper.getMainLooper()) ad sayılmaz."""
    metin = metin.strip()
    if "=" in metin and not metin.startswith("="):       # Kotlin adlı argüman: listener = x
        metin = metin.split("=", 1)[1].strip()
    if "(" in metin or "{" in metin:
        return ""
    adlar = re.findall(r"\w+", metin)
    return adlar[-1] if adlar else ""


class AcKapaKurali(KokuKurali):
    rule_id: str = ""
    ac_metotlari: set[str] = set()
    kapat_metotlari: set[str] = set()
    en_az_arguman: int = 1

    # --- alt sınıfların doldurduğu kısımlar ---
    def uygun_mu(self, dosya: KodDosyasi, cagri: Cagri) -> bool:
        """Bu açma çağrısı gerçekten bu kokuya mı ait? (yanlış uyarıyı önlemek için)"""
        return cagri.arguman_sayisi >= self.en_az_arguman

    def kasitli_olabilir(self, dosya: KodDosyasi, cagri: Cagri) -> bool:
        """Sürekli açık kalması bilinçli olabilecek bir kullanım mı? (navigasyon, adım sayar)"""
        return False

    def mesaj(self, cagri: Cagri, durum: str, neden: str) -> str:
        raise NotImplementedError

    # --- ortak mantık ---
    def kontrol_et(self, dosya: KodDosyasi) -> list[Bulgu]:
        cagrilar = dosya.cagrilar()
        kapatilanlar = {
            _ad(c.argumanlar[0]) for c in cagrilar
            if c.metot in self.kapat_metotlari and c.argumanlar
        }
        kapatilanlar.discard("")

        bulgular = []
        for c in cagrilar:
            if c.metot not in self.ac_metotlari or not self.uygun_mu(dosya, c):
                continue
            adlar = {_ad(a) for a in c.argumanlar} - {""}
            if adlar & kapatilanlar:
                continue                      # aynı dinleyici bir yerde kapatılıyor
            bulgular.append(self._bulgu(dosya, c, adlar))
        return bulgular

    def _bulgu(self, dosya: KodDosyasi, cagri: Cagri, adlar: set[str]) -> Bulgu:
        ifade = ifadesi(cagri.dugum)
        bas, son = ifade.start_point[0] + 1, ifade.end_point[0] + 1

        if self.kasitli_olabilir(dosya, cagri):
            durum, onem, neden = "suspicious", "medium", "kasitli"
        elif self._baska_yerde_kapatilabilir(dosya, adlar):
            durum, onem, neden = "suspicious", "medium", "baska_sinif"
        else:
            durum, onem, neden = "confirmed", "high", ""

        return Bulgu(
            smell=self.koku, rule_id=self.rule_id, severity=onem, status=durum,
            file=dosya.goreli_yol, language=dosya.dil, line=bas, end_line=son,
            message=self.mesaj(cagri, durum, neden), before=dosya.satir_araligi(bas, son),
        )

    def _baska_yerde_kapatilabilir(self, dosya: KodDosyasi, adlar: set[str]) -> bool:
        """Dinleyici `this`, yerel değişken ya da private alansa başka sınıf kapatamaz.
        Dışarıdan gelen ya da private olmayan bir alansa kapatma başka bir dosyada olabilir."""
        if "this" in adlar:
            return False
        for ad in adlar:
            tanimlar = dosya.tanimlar(ad)
            if tanimlar and all((not t.alan_mi) or t.ozel_mi for t in tanimlar):
                return False
        return True
