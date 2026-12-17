"""Sensör kokusu: sensör dinleyicisi kaydediliyor ama hiç kaldırılmıyor.

Açma:  sensorManager.registerListener(dinleyici, sensor, hiz, ...)
Kapat: sensorManager.unregisterListener(dinleyici[, sensor])

Yanlış uyarıyı önlemek için yalnızca dosyada SensorManager geçiyorsa ve
registerListener en az 3 argümanla çağrılıyorsa bakılır (başka kütüphanelerin
registerListener metotları genelde tek argümanlıdır).

Durum ve önem:
- Dinleyici bu sınıfa ait (this, yerel değişken, private alan): confirmed, high.
- Dinleyici dışarıdan geliyor ya da private olmayan bir alan: suspicious, medium.
- Adım sayar / önemli hareket gibi arka planda çalışmak üzere tasarlanmış,
  az pil harcayan sensörler: suspicious, medium (bilinçli olabilir).
"""
import re

from engine.kurallar.ac_kapa import AcKapaKurali

_ARKA_PLAN_SENSORLERI = re.compile(r"TYPE_STEP_COUNTER|TYPE_STEP_DETECTOR|TYPE_SIGNIFICANT_MOTION")


class SensorKurali(AcKapaKurali):
    koku = "sensor"
    rule_id = "SensorListenerNotUnregistered"
    ac_metotlari = {"registerListener"}
    kapat_metotlari = {"unregisterListener"}
    en_az_arguman = 3

    def uygun_mu(self, dosya, cagri) -> bool:
        return super().uygun_mu(dosya, cagri) and b"SensorManager" in dosya.kaynak

    def kasitli_olabilir(self, dosya, cagri) -> bool:
        return bool(_ARKA_PLAN_SENSORLERI.search(dosya.kaynak.decode("utf-8", errors="replace")))

    def kapat_metodu(self, dosya, cagri) -> str:
        return "unregisterListener"

    def dinleyici_argumani(self, cagri):
        return cagri.argumanlar[0] if cagri.argumanlar else None

    def mesaj(self, cagri, durum, neden) -> str:
        if neden == "kasitli":
            return ("Sensör dinleyicisi kaldırılmıyor. Adım sayar gibi arka planda çalışması gereken "
                    "bir sensörse bilinçli olabilir; değilse unregisterListener() ile kaldırılmalı.")
        temel = ("registerListener() çağrılıyor ama aynı dinleyici için unregisterListener() bu dosyada "
                 "hiçbir yerde çağrılmıyor. Ekran ya da servis kapansa da sensör okunmaya devam eder.")
        if neden == "baska_sinif":
            temel += " Kaldırma başka bir sınıfta olabilir; kontrol edin."
        return temel
