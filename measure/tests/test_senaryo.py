import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import senaryo  # noqa: E402


def test_uc_uygulama_tanimli():
    assert sorted(senaryo.UYGULAMALAR) == ["konum", "sensor", "wakelock"]


@pytest.mark.parametrize("uyg,surum,beklenen", [
    ("wakelock", "kokulu", "com.wattsmell.wakelock.kokulu"),
    ("wakelock", "temiz", "com.wattsmell.wakelock.temiz"),
    ("konum", "kokulu", "com.wattsmell.konum.kokulu"),
    ("konum", "temiz", "com.wattsmell.konum.temiz"),
    ("sensor", "smelly", "com.wattsmell.sensorsmell.smelly"),
    ("sensor", "clean", "com.wattsmell.sensorsmell.clean"),
])
def test_paket_adi(uyg, surum, beklenen):
    assert senaryo.paket_adi(uyg, surum) == beklenen


def test_yanlis_surum_reddedilir():
    with pytest.raises(ValueError):
        senaryo.paket_adi("sensor", "kokulu")


def test_her_uygulamada_gerekli_alanlar():
    for cfg in senaryo.UYGULAMALAR.values():
        for alan in ("paket", "surumler", "activity", "baslat", "durdur", "izinler"):
            assert cfg[alan]
        assert cfg["activity"].startswith(cfg["paket"])


def test_on_plan_servis():
    assert senaryo.on_plan_servis_var("  ServiceRecord{x}\n    isForeground=true foregroundId=1")
    assert not senaryo.on_plan_servis_var("  ServiceRecord{x}\n    isForeground=false")
    assert not senaryo.on_plan_servis_var("(nothing)")


def test_turkce_dugme_bulunur():
    xml = '<node text="Senkronizasyonu başlat" bounds="[10,100][310,160]" />'
    assert senaryo.olcum.dugme_merkezi(xml, "Senkronizasyonu başlat") == (160, 130)
    xml2 = '<node text="KONUM TAKİBİNİ BAŞLAT" bounds="[0,0][200,100]" />'
    assert senaryo.olcum.dugme_merkezi(xml2, "Konum takibini başlat") == (100, 50)
