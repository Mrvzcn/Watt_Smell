import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import olcum  # noqa: E402

STATS = """\
  Estimated power use (mAh):
    Capacity: 4000, Computed drain: 5.1
    UID u0a305: 0.257 ( cpu=0.2 sensors=0.045 )
    UID u0a99: 1.2 ( cpu=1.2 )

  u0a305:
    Wake lock x: 1s 5ms (1 times) max=10 actual=10 realtime
    Sensor 4: 4m 58s 100ms realtime (1 times)
    Sensor 7: 2s 0ms realtime (1 times)
    Foreground activities: 8s 12ms realtime (1 times)
  u0a99:
    Sensor 4: 9m 0s 0ms realtime (1 times)
"""


def test_sure():
    assert olcum.sure_saniye("2m 0s 749ms") == 120.749
    assert olcum.sure_saniye("59s 618ms") == 59.618


def test_guc_ve_sensor_payi():
    assert olcum.tahmini_guc_mah(STATS, "u0a305") == 0.257
    assert olcum.sensor_mah(STATS, "u0a305") == 0.045
    assert olcum.sensor_mah(STATS, "u0a99") == 0.0
    assert olcum.tahmini_guc_mah(STATS, "u0a1") is None


def test_sensor_suresi_sadece_kendi_blogu():
    assert abs(olcum.sensor_suresi(STATS, "u0a305") - 300.1) < 1e-6
    assert olcum.sensor_suresi(STATS, "u0a99") == 540.0
    assert olcum.sensor_suresi(STATS, "u0a1") is None


def test_sensorservice():
    acik = "Connection Number: 1\n  package: com.wattsmell.sensorsmell.smelly\n  Accelerometer 0x1 | rate=fastest\n"
    assert olcum.sensor_acik_mi(acik, "com.wattsmell.sensorsmell.smelly")
    assert not olcum.sensor_acik_mi(acik, "com.wattsmell.sensorsmell.clean")


def test_dugme():
    xml = '<node text="Sensoru baslat" bounds="[100,200][300,260]" />'
    assert olcum.dugme_merkezi(xml, "SENSORU BASLAT") == (200, 230)
    assert olcum.uid_kisa_ad(10305) == "u0a305"


def test_uid_bul_android_14_ve_sonrasi_appId():
    """Android 14+ dumpsys package çıktısında userId= yerine appId= yazar (Samsung A56, Android 17)."""
    cikti = "    uid=10417 gids=[] type=0 prot=signature\n    appId=10417\n    installerPackageUid=-1\n"
    assert olcum.uid_bul(cikti) == 10417
    assert olcum.uid_bul("    userId=10305\n") == 10305
