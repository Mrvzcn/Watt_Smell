"""Konum kokusu: konum güncellemeleri isteniyor ama hiç durdurulmuyor.

Açma:  requestLocationUpdates(...)                      (LocationManager ve FusedLocationProviderClient)
Kapat: removeUpdates(dinleyici) / removeLocationUpdates(dinleyici)

Durum ve önem:
- Dinleyici bu sınıfa ait (this, yerel değişken, private alan): confirmed, high.
- Dinleyici dışarıdan geliyor ya da private olmayan bir alan: suspicious, medium
  (kapatma başka bir sınıfta olabilir).
- Dosya bir navigasyon/rota takibi gibi görünüyorsa: suspicious, medium
  (sürekli konum bilinçli olabilir).
"""
import re

from engine.kurallar.ac_kapa import AcKapaKurali

_NAVIGASYON = re.compile(r"navig|navigasyon|rota|route|turn.?by.?turn", re.IGNORECASE)


class KonumKurali(AcKapaKurali):
    koku = "location"
    rule_id = "LocationUpdatesNotRemoved"
    ac_metotlari = {"requestLocationUpdates"}
    kapat_metotlari = {"removeUpdates", "removeLocationUpdates"}
    en_az_arguman = 2

    def kasitli_olabilir(self, dosya, cagri) -> bool:
        return bool(_NAVIGASYON.search(dosya.goreli_yol))

    def mesaj(self, cagri, durum, neden) -> str:
        if neden == "kasitli":
            return ("Konum güncellemeleri durdurulmuyor. Bu bir navigasyon servisiyse bilinçli olabilir; "
                    "değilse removeUpdates() / removeLocationUpdates() ile kapatılmalı.")
        temel = ("requestLocationUpdates() çağrılıyor ama aynı dinleyici için removeUpdates() / "
                 "removeLocationUpdates() bu dosyada hiçbir yerde çağrılmıyor. "
                 "Servis ya da ekran kapansa da GPS çalışmaya devam eder.")
        if neden == "baska_sinif":
            temel += " Kapatma başka bir sınıfta olabilir; kontrol edin."
        return temel
