#!/usr/bin/env python3
"""EnergyMeter arayüzü ve BatteryStatsMeter adaptörü (Görev 19, Adapter kalıbı).

Neden Adapter?
  Ölçüm betiği "enerji ölçen bir şey"e ihtiyaç duyar; o şeyin adb + batterystats mı,
  güç ölçer donanım mı, başka bir araç mı olduğunu bilmek istemez. Betik yalnızca
  EnergyMeter arayüzünü (hazirla / oku) görür. Android'in `dumpsys batterystats`
  çıktısı bu arayüze BatteryStatsMeter sınıfı ile uyarlanır. İleride başka bir ölçer
  (ör. Monsoon) yalnızca yeni bir alt sınıf olur, betik değişmez.

Bu dosya senaryoyu ÇALIŞTIRMAZ; yalnızca sayaçları sıfırlar ve okur.
"""
import os
import re
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olcum  # noqa: E402  (adb yardımcıları ve batterystats ayrıştırıcıları)


@dataclass
class Olcum:
    """Bir ölçüm turunun sonucu. Ölçülemeyen alan None kalır (CSV'ye boş yazılır)."""
    mah: float = None          # uygulamanın tahmini güç tüketimi (mAh)
    energy_mj: float = None    # batterystats vermez; donanım ölçer eklenirse dolar
    wakelock_s: float = None   # wake lock tutulan süre (sn)
    gps_s: float = None        # GPS açık kalma süresi (sn)
    sensor_s: float = None     # sensör dinleme süresi (sn)
    ek: dict = field(default_factory=dict)   # CSV'ye girmeyen ek bilgiler


class EnergyMeter(ABC):
    """Enerji ölçer arayüzü: önce hazirla(), senaryo bitince oku()."""

    @abstractmethod
    def hazirla(self, paket):
        """Ölçümden hemen önce sayaçları sıfırlar."""

    @abstractmethod
    def oku(self, paket):
        """Sayaçları okuyup Olcum döndürür."""


# ---- batterystats ayrıştırıcıları (telefonsuz test edilebilir) ----

def _blok_suresi(batterystats, uid_ad, desen):
    blok = olcum.uid_blogu(batterystats, uid_ad)
    if blok is None:
        return None
    toplam = 0.0
    for satir in blok:
        m = re.match(desen, satir)
        if m:
            toplam += olcum.sure_saniye(m.group(1))
    return toplam


def wakelock_suresi(batterystats, uid_ad):
    """UID bölümündeki 'Wake lock ...: 10s 5ms (1 times) ...' satırlarının toplamı (sn).

    Satırda 'partial' gibi bir tür kelimesi olabilir; süre ilk parantezden önceki kısımdır.
    """
    return _blok_suresi(
        batterystats, uid_ad,
        r"\s*Wake lock\s+.*?:\s*(.+?)(?:\s+(?:partial|full|window|draw))?\s*\(\d+ times\)")


def gps_suresi(batterystats, uid_ad):
    """'Sensor GPS: ...' ya da 'Sensor -10000: ...' satırı (GPS, sensör numarası -10000'dir)."""
    return _blok_suresi(
        batterystats, uid_ad,
        r"\s*Sensor\s+(?:GPS|-10000):\s*(.+?)\s+realtime")


def sensor_suresi_gpssiz(batterystats, uid_ad):
    """Gerçek sensörlerin toplamı: GPS satırları hariç ('Sensor GPS' ve 'Sensor actualGPS').
    GPS, ayrıca gps_s olarak yazılır."""
    return _blok_suresi(
        batterystats, uid_ad,
        r"\s*Sensor\s+(?!\S*GPS\S*:|-10000:)\S+:\s*(.+?)\s+realtime")


class BatteryStatsMeter(EnergyMeter):
    """adb üzerinden `dumpsys batterystats` okuyan ölçer."""

    def __init__(self, cihaz):
        self.cihaz = cihaz

    def _uid_ad(self, paket):
        cikti = olcum.kabuk(self.cihaz, "dumpsys package %s | grep -E 'userId=|appId='" % paket)
        uid = olcum.uid_bul(cikti)
        if uid is None:
            raise RuntimeError("Paket bulunamadı: %s (uygulama bu telefona kurulu mu?)" % paket)
        return olcum.uid_kisa_ad(uid)

    def hazirla(self, paket):
        self._uid_ad(paket)  # paket kurulu değilse ölçüme başlamadan hata ver
        olcum.kabuk(self.cihaz, "dumpsys batterystats --reset")

    def oku(self, paket):
        uid_ad = self._uid_ad(paket)
        ham = olcum.kabuk(self.cihaz, "dumpsys batterystats")
        sonuc = ayristir(ham, uid_ad)
        sonuc.ek["ham_batterystats"] = ham
        return sonuc


def ayristir(batterystats, uid_ad):
    """Ham batterystats metninden Olcum üretir (adb gerektirmez)."""
    return Olcum(
        mah=olcum.tahmini_guc_mah(batterystats, uid_ad),
        wakelock_s=wakelock_suresi(batterystats, uid_ad),
        gps_s=gps_suresi(batterystats, uid_ad),
        sensor_s=sensor_suresi_gpssiz(batterystats, uid_ad),
        ek={"sensor_mah": olcum.sensor_mah(batterystats, uid_ad), "uid": uid_ad},
    )
