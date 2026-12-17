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

    @staticmethod
    def _fused_mi(dosya, cagri) -> bool:
        """FusedLocationProviderClient mı, LocationManager mı?"""
        metin = dosya.kaynak.decode("utf-8", errors="replace")
        return ("FusedLocationProviderClient" in metin or "LocationServices" in metin
                or cagri.arguman_sayisi <= 3)

    def kapat_metodu(self, dosya, cagri) -> str:
        return "removeLocationUpdates" if self._fused_mi(dosya, cagri) else "removeUpdates"

    @staticmethod
    def _son_dinleyici(argumanlar: list[str], ilkini_atla: bool) -> str | None:
        """Argümanlar içinde dinleyici olabilecek son yalın ad.
        Sayılar, çağrılar (Looper.getMainLooper()), metot referansları (handler::post)
        ve looper / executor / handler adları atlanır.
          LocationManager:        (saglayici, sure, mesafe, dinleyici[, looper])
          Fused:                  (istek, callback[, looper])  /  (istek, executor, callback)
          LocationManagerCompat:  (locationManager, saglayici, istek, executor, dinleyici)"""
        adaylar = argumanlar[1:] if ilkini_atla else argumanlar
        for a in reversed(adaylar):
            a = a.strip()
            if any(k in a for k in ("(", "::", "{", "->")) or not re.fullmatch(r"[\w.?!]+", a):
                continue
            if re.fullmatch(r"[\d_.]+[LlFfDd]?", a) or re.search(r"(?i)looper|executor|handler", a):
                continue
            return a
        return None

    def dinleyici_argumani(self, cagri):
        return self._son_dinleyici(cagri.argumanlar, ilkini_atla=True)

    def kapat_dinleyicisi(self, cagri):
        # removeUpdates(dinleyici)  /  LocationManagerCompat.removeUpdates(locationManager, dinleyici)
        return self._son_dinleyici(cagri.argumanlar, ilkini_atla=False)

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
