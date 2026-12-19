import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import olcum_turu  # noqa: E402
import tekrarli  # noqa: E402


def test_plan_karisik_ve_tekrarlanabilir():
    p1 = tekrarli.plan_olustur({}, ("kokulu", "temiz"), 10, 22)
    p2 = tekrarli.plan_olustur({}, ("kokulu", "temiz"), 10, 22)
    assert p1 == p2 and len(p1) == 20
    assert p1.count("kokulu") == 10 and p1.count("temiz") == 10
    assert p1 != ["kokulu"] * 10 + ["temiz"] * 10       # sıralı değil
    assert tekrarli.plan_olustur({}, ("kokulu", "temiz"), 10, 23) != p1


def test_plan_devam_eder():
    p = tekrarli.plan_olustur({"kokulu": 7, "temiz": 10}, ("kokulu", "temiz"), 10, 22)
    assert p == ["kokulu"] * 3
    assert tekrarli.plan_olustur({"kokulu": 12, "temiz": 10}, ("kokulu", "temiz"), 10, 22) == []


def test_mevcut_sayilar(tmp_path):
    yol = str(tmp_path / "o.csv")
    assert tekrarli.mevcut_sayilar(yol, "WAKELOCK_LEAK") == {}

    class S:  # sonuç taklidi
        mah, energy_mj, wakelock_s, gps_s, sensor_s = 0.2, None, 5, None, None

    for surum, run in (("kokulu", 1), ("kokulu", 2), ("temiz", 1)):
        olcum_turu.csv_yaz(yol, olcum_turu.csv_satiri("WAKELOCK_LEAK", surum, run, S, 50, "z"))
    assert tekrarli.mevcut_sayilar(yol, "WAKELOCK_LEAK") == {"kokulu": 2, "temiz": 1}
    assert tekrarli.mevcut_sayilar(yol, "SENSOR_LEAK") == {}
