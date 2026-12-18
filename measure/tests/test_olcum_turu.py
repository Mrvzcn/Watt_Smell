import csv
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import enerji_meter  # noqa: E402
import olcum_turu  # noqa: E402

STATS = """\
  Estimated power use (mAh):
    Capacity: 4000, Computed drain: 5.1
    UID u0a305: 0.257 ( cpu=0.2 sensors=0.045 )

  u0a305:
    Wake lock WattSmell:sync: 10s 5ms partial (1 times) max=10005 actual=10005 realtime
    Wake lock other: 2s 0ms (1 times) max=2000 actual=2000 realtime
    Sensor actualGPS: 1m 29s 900ms realtime (1 times)
    Sensor GPS: 1m 30s 0ms realtime (1 times)
    Sensor 4: 4m 58s 100ms realtime (1 times)
    Foreground activities: 8s 12ms realtime (1 times)
  u0a99:
    Wake lock x: 99s 0ms (1 times) max=1 actual=1 realtime
"""


def test_arayuz_dogrudan_olusturulamaz():
    with pytest.raises(TypeError):
        enerji_meter.EnergyMeter()


def test_ayristir():
    o = enerji_meter.ayristir(STATS, "u0a305")
    assert o.mah == 0.257
    assert abs(o.wakelock_s - 12.005) < 1e-6
    assert o.gps_s == 90.0
    assert abs(o.sensor_s - 298.1) < 1e-6      # GPS sensör toplamına karışmaz
    assert o.energy_mj is None


def test_ayristir_olmayan_uid():
    o = enerji_meter.ayristir(STATS, "u0a1")
    assert o.mah is None and o.wakelock_s is None and o.gps_s is None


class SahteMeter(enerji_meter.EnergyMeter):
    def __init__(self):
        self.olaylar = []

    def hazirla(self, paket):
        self.olaylar.append(("hazirla", paket))

    def oku(self, paket):
        self.olaylar.append(("oku", paket))
        return enerji_meter.Olcum(mah=0.3, wakelock_s=12.0, ek={"ham_batterystats": "HAM"})


def test_tur_csv_yazar_ve_tekrar_artar(tmp_path):
    meter = SahteMeter()
    yolu = str(tmp_path / "o.csv")
    olaylar = []

    def sahte_senaryo(cihaz, uyg, surum, sure, durdur=False, yaz=print):
        olaylar.append(("senaryo", uyg, surum, sure, durdur))
        return {"servis_calisiyor": True, "ekran_kapali_sn": sure}

    ortak = dict(senaryo_fn=sahte_senaryo, pil_fn=lambda: 55, temizle_fn=lambda: olaylar.append("temizle"),
                 ham_klasor=str(tmp_path / "ham"), yaz=lambda *_: None)
    olcum_turu.tur_calistir(meter, "X", "wakelock", "kokulu", 60, False, yolu, **ortak)
    olcum_turu.tur_calistir(meter, "X", "wakelock", "kokulu", 60, False, yolu, **ortak)
    olcum_turu.tur_calistir(meter, "X", "wakelock", "temiz", 60, False, yolu, **ortak)

    satirlar = list(csv.DictReader(open(yolu)))
    assert list(satirlar[0].keys()) == olcum_turu.CSV_BASLIK
    assert [(s["version"], s["run"]) for s in satirlar] == [("kokulu", "1"), ("kokulu", "2"), ("temiz", "1")]
    assert satirlar[0]["smell_id"] == "WAKELOCK_LEAK" and satirlar[0]["mah"] == "0.3"
    assert satirlar[0]["gps_s"] == "" and satirlar[0]["battery_level"] == "55"
    # sıra: sayaç sıfırla -> senaryo -> oku -> temizle
    assert meter.olaylar[0] == ("hazirla", "com.wattsmell.wakelock.kokulu")
    assert olaylar[0][0] == "senaryo" and olaylar[1] == "temizle"
    assert len(os.listdir(tmp_path / "ham")) == 3


def test_senaryo_hata_verirse_temizlenir(tmp_path):
    temiz = []

    def bozuk(*a, **k):
        raise RuntimeError("düğme yok")

    with pytest.raises(RuntimeError):
        olcum_turu.tur_calistir(SahteMeter(), "X", "konum", "temiz", 1, False, str(tmp_path / "o.csv"),
                                senaryo_fn=bozuk, pil_fn=lambda: 50, temizle_fn=lambda: temiz.append(1),
                                yaz=lambda *_: None)
    assert temiz == [1] and not (tmp_path / "o.csv").exists()


def test_adapter_adb_ile(monkeypatch):
    cagrilar = []

    def sahte_kabuk(cihaz, komut):
        cagrilar.append(komut)
        if komut.startswith("dumpsys package"):
            return "    userId=10305\n"
        if komut == "dumpsys batterystats":
            return STATS
        return ""

    monkeypatch.setattr(enerji_meter.olcum, "kabuk", sahte_kabuk)
    m = enerji_meter.BatteryStatsMeter("X")
    m.hazirla("p")
    assert "dumpsys batterystats --reset" in cagrilar
    o = m.oku("p")
    assert o.mah == 0.257 and o.ek["uid"] == "u0a305"
