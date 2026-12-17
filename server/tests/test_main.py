"""Görev 9: sunucu testleri. Çalıştırma (depo kökünden): pytest server/tests"""
import json
import sys
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))

from server.main import app  # noqa: E402

istemci = TestClient(app)
SEMA = json.loads((KOK / "docs" / "result.schema.json").read_text(encoding="utf-8"))
KOKULU = KOK / "engine" / "tests" / "ornekler" / "wakelock" / "kokulu" / "K1_HicBirakilmiyor.java"
TEMIZ = KOK / "engine" / "tests" / "ornekler" / "wakelock" / "temiz" / "T1_Finally.java"


def _yukle(ad: str, icerik: bytes):
    return istemci.post("/api/analizler", files={"dosya": (ad, icerik)})


def test_saglik():
    cevap = istemci.get("/api/saglik")
    assert cevap.status_code == 200
    assert cevap.json()["durum"] == "ok"


def test_kokulu_dosyada_uyari_var_ve_sema_gecerli():
    cevap = _yukle(KOKULU.name, KOKULU.read_bytes())
    assert cevap.status_code == 200
    sonuc = cevap.json()
    jsonschema.validate(sonuc, SEMA)
    assert sonuc["project"] == "K1_HicBirakilmiyor"  # dosya adından
    assert sonuc["files_scanned"] == 1
    assert [b["smell"] for b in sonuc["findings"]] == ["wakelock"]
    assert sonuc["findings"][0]["file"] == KOKULU.name


def test_temiz_dosyada_uyari_yok():
    cevap = _yukle(TEMIZ.name, TEMIZ.read_bytes())
    assert cevap.status_code == 200
    assert cevap.json()["findings"] == []


def test_yanlis_uzanti_reddedilir():
    cevap = _yukle("virus.exe", b"MZ...")
    assert cevap.status_code == 400


def test_bos_dosya_reddedilir():
    assert _yukle("Bos.java", b"   ").status_code == 400


def test_buyuk_dosya_reddedilir():
    assert _yukle("Buyuk.java", b"a" * (1024 * 1024 + 1)).status_code == 413


def test_yol_iceren_dosya_adi_temizlenir():
    cevap = _yukle("../../gizli/" + KOKULU.name, KOKULU.read_bytes())
    assert cevap.status_code == 200
    assert cevap.json()["findings"][0]["file"] == KOKULU.name
