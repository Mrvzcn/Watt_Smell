import csv
import json
import os
import sys

import numpy as np
from scipy.stats import mannwhitneyu

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import analiz  # noqa: E402

BASLIK = ["smell_id", "version", "run", "mah", "energy_mj", "wakelock_s", "gps_s", "sensor_s",
          "battery_level", "timestamp"]


def csv_yaz(yol, satirlar):
    with open(yol, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(BASLIK)
        for smell, surum, run, mah in satirlar:
            w.writerow([smell, surum, run, mah, "", "", "", "", 50, "z"])


def test_bes_sayi():
    assert analiz.bes_sayi([1, 2, 3, 4, 5]) == [1.0, 2.0, 3.0, 4.0, 5.0]
    assert analiz.bes_sayi([10, 20]) == [10.0, 12.5, 15.0, 17.5, 20.0]


def test_karsilastir_scipy_ile_ayni():
    s = [0.50, 0.52, 0.48, 0.55, 0.51, 0.49]
    c = [0.10, 0.12, 0.11, 0.09, 0.13, 0.10]
    r = analiz.karsilastir(s, c)
    assert abs(r["pValue"] - mannwhitneyu(s, c, alternative="two-sided").pvalue) < 1e-12
    assert r["smelly"][2] == round(float(np.median(s)), 4)
    assert 70 < r["medyan_fark_yuzde"] < 85
    assert r["runsSmelly"] == 6 and r["runsClean"] == 6


def test_csv_surum_adlari_ve_bos_satirlar(tmp_path):
    yol = str(tmp_path / "olcum_a.csv")
    csv_yaz(yol, [("WAKELOCK_LEAK", "kokulu", 1, 0.5), ("WAKELOCK_LEAK", "temiz", 1, 0.1),
                  ("SENSOR_LEAK", "smelly", 1, 0.3), ("SENSOR_LEAK", "clean", 1, 0.2),
                  ("SENSOR_LEAK", "clean", 2, ""), ("BILINMEYEN", "kokulu", 1, 1.0)])
    veri, atlanan = analiz.csv_oku([yol])
    assert veri["wakelock"] == {"smelly": [0.5], "clean": [0.1]}
    assert veri["sensor"] == {"smelly": [0.3], "clean": [0.2]}
    assert atlanan == 2


def test_analiz_yetersiz_veri_atlanir():
    veri = {"wakelock": {"smelly": [0.5, 0.6, 0.55], "clean": [0.1, 0.12, 0.11]},
            "location": {"smelly": [1.0], "clean": [0.5]}}
    sonuc, uyari = analiz.analiz_et(veri)
    assert [r["smell"] for r in sonuc] == ["wakelock"]
    assert any("Konum: yetersiz" in u for u in uyari)
    assert any("Sensör: veri yok" in u for u in uyari)
    assert any("WakeLock: tur sayısı 10'dan az" in u for u in uyari)


def test_site_json_biçimi(tmp_path):
    rng = np.random.default_rng(1)
    veri = {"wakelock": {"smelly": list(rng.normal(0.5, 0.03, 10)), "clean": list(rng.normal(0.12, 0.02, 10))}}
    sonuc, _ = analiz.analiz_et(veri)
    j = analiz.site_json(sonuc)
    assert set(j[0]) == {"smell", "smelly", "clean", "pValue", "runsSmelly", "runsClean"}   # types.ts ile aynı
    assert len(j[0]["smelly"]) == 5 and j[0]["smelly"] == sorted(j[0]["smelly"])
    json.dumps(j)
    yollar = analiz.grafik_ciz(veri, sonuc, str(tmp_path))
    assert all(os.path.getsize(y) > 2000 for y in yollar) and len(yollar) == 2
    analiz.tablo_yaz(sonuc, str(tmp_path / "ozet.csv"))
    satirlar = list(csv.reader(open(tmp_path / "ozet.csv")))
    assert satirlar[1][0] == "WakeLock" and satirlar[1][-1] == "evet"
