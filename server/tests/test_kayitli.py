"""Görev 21: kayıtlı analizler, düzelt / geri al ve düzeltilmiş dosyayı indirme."""
import io
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))

from server import main  # noqa: E402
from server.depo import BellekDeposu, KayitliAnaliz  # noqa: E402

istemci = TestClient(main.app)
KOKULU_WL = KOK / "apps" / "wakelock" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "wakelock" / "Senkronizasyon.kt"
KOKULU_KONUM = KOK / "apps" / "konum" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "konum" / "KonumTakibi.kt"


@pytest.fixture(autouse=True)
def bos_depo(monkeypatch):
    """Her test temiz bir depoyla başlar."""
    monkeypatch.setattr(main, "depo", BellekDeposu())


def analiz_yukle(yol: Path) -> dict:
    cevap = istemci.post("/api/analizler", files={"dosya": (yol.name, yol.read_bytes())})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_analiz_kaydedilir_ve_tekrar_getirilir():
    sonuc = analiz_yukle(KOKULU_WL)
    cevap = istemci.get(f"/api/analizler/{sonuc['analysis_id']}")
    assert cevap.status_code == 200
    assert cevap.json() == sonuc


def test_her_analizin_kimligi_farkli():
    a, b = analiz_yukle(KOKULU_WL), analiz_yukle(KOKULU_WL)
    assert a["analysis_id"] != b["analysis_id"]


def test_son_analiz():
    assert istemci.get("/api/analizler/son").json() == {"analysis_id": None}
    sonuc = analiz_yukle(KOKULU_WL)
    assert istemci.get("/api/analizler/son").json() == {"analysis_id": sonuc["analysis_id"]}


def test_olmayan_analiz_404():
    assert istemci.get("/api/analizler/a_yok").status_code == 404


def test_duzeltilmis_dosyanin_tamami_iner():
    sonuc = analiz_yukle(KOKULU_WL)
    uyari = sonuc["findings"][0]
    cevap = istemci.get(f"/api/analizler/{sonuc['analysis_id']}/uyarilar/{uyari['id']}/duzeltilmis-dosya")
    assert cevap.status_code == 200
    assert "Senkronizasyon.kt" in cevap.headers["content-disposition"]
    metin = cevap.text
    orijinal = KOKULU_WL.read_text(encoding="utf-8")
    assert "kilit?.release()" in metin and "kilit?.release()" not in orijinal
    # Dosyanın geri kalanı aynen duruyor
    assert metin.startswith("package com.wattsmell.wakelock")
    assert "private fun veriyiIsle()" in metin


def test_duzelt_ve_geri_al():
    sonuc = analiz_yukle(KOKULU_WL)
    kimlik, uyari = sonuc["analysis_id"], sonuc["findings"][0]["id"]
    adres = f"/api/analizler/{kimlik}/uyarilar/{uyari}/duzeltme"
    assert istemci.post(adres).status_code == 204
    assert main.depo.getir(kimlik).uygulanan == {uyari}
    assert istemci.delete(adres).status_code == 204
    assert main.depo.getir(kimlik).uygulanan == set()


def test_duzeltmesi_olmayan_uyari_400():
    sonuc = analiz_yukle(KOKULU_KONUM)          # konum kuralı düzeltme önermiyor
    uyari = sonuc["findings"][0]
    assert uyari["fix"] is None
    kok = f"/api/analizler/{sonuc['analysis_id']}/uyarilar/{uyari['id']}"
    assert istemci.post(f"{kok}/duzeltme").status_code == 400
    assert istemci.get(f"{kok}/duzeltilmis-dosya").status_code == 400


def test_olmayan_uyari_404():
    sonuc = analiz_yukle(KOKULU_WL)
    assert istemci.post(f"/api/analizler/{sonuc['analysis_id']}/uyarilar/f99/duzeltme").status_code == 404


def test_zipteki_dosyanin_duzeltmesi():
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("proje/app/Senkronizasyon.kt", KOKULU_WL.read_bytes())
    cevap = istemci.post("/api/analizler", files={"dosya": ("proje.zip", tampon.getvalue())})
    sonuc = cevap.json()
    uyari = sonuc["findings"][0]
    assert uyari["file"] == "proje/app/Senkronizasyon.kt"
    indir = istemci.get(f"/api/analizler/{sonuc['analysis_id']}/uyarilar/{uyari['id']}/duzeltilmis-dosya")
    assert indir.status_code == 200 and "kilit?.release()" in indir.text


def test_yok_say_ve_geri_al():
    sonuc = analiz_yukle(KOKULU_WL)
    kimlik, uyari = sonuc["analysis_id"], sonuc["findings"][0]["id"]
    assert istemci.get(f"/api/analizler/{kimlik}/yok-sayilanlar").json() == []
    assert istemci.put(f"/api/analizler/{kimlik}/uyarilar/{uyari}/yok-say").status_code == 204
    assert istemci.get(f"/api/analizler/{kimlik}/yok-sayilanlar").json() == [uyari]
    assert istemci.delete(f"/api/analizler/{kimlik}/uyarilar/{uyari}/yok-say").status_code == 204
    assert istemci.get(f"/api/analizler/{kimlik}/yok-sayilanlar").json() == []


def test_depo_kapasitesi_eskiyi_siler():
    depo = BellekDeposu(kapasite=2)
    for i in range(3):
        depo.kaydet(KayitliAnaliz(sonuc={"analysis_id": f"a{i}", "findings": []}, dosyalar={}))
    assert depo.getir("a0") is None
    assert depo.son().kimlik == "a2"


def test_secilen_kokular_aranir():
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("p/Senkronizasyon.kt", KOKULU_WL.read_bytes())
        z.writestr("p/KonumTakibi.kt", KOKULU_KONUM.read_bytes())
    veri = tampon.getvalue()
    hepsi = istemci.post("/api/analizler", files={"dosya": ("p.zip", veri)}).json()
    assert sorted(u["smell"] for u in hepsi["findings"]) == ["location", "wakelock"]
    yalniz = istemci.post("/api/analizler", files={"dosya": ("p.zip", veri)},
                          data={"kokular": ["location"]}).json()
    assert [u["smell"] for u in yalniz["findings"]] == ["location"]


def test_bilinmeyen_koku_400():
    cevap = istemci.post("/api/analizler", files={"dosya": (KOKULU_WL.name, KOKULU_WL.read_bytes())},
                         data={"kokular": ["pil"]})
    assert cevap.status_code == 400


def test_tarayici_dosya_adini_okuyabilir():
    """Farklı porttaki arayüz Content-Disposition başlığını görebilmeli (CORS)."""
    sonuc = analiz_yukle(KOKULU_WL)
    cevap = istemci.get(
        f"/api/analizler/{sonuc['analysis_id']}/uyarilar/f1/duzeltilmis-dosya",
        headers={"Origin": "http://localhost:5173"},
    )
    assert "content-disposition" in cevap.headers["access-control-expose-headers"].lower()
