"""Görev 18: zip yükleme, GitHub indirme ve güvenlik testleri.

Kötü zip'ler testin içinde üretilir; depoda zararlı dosya tutulmaz.
GitHub'a gerçek istek atılmaz: indirme fonksiyonu yerine sahte bir fonksiyon konur.
"""
import io
import stat
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK))

from server import github, guvenlik  # noqa: E402
from server.main import app  # noqa: E402

istemci = TestClient(app)
ORNEK = KOK / "engine" / "tests" / "ornekler" / "wakelock"
KOKULU = (ORNEK / "kokulu" / "K1_HicBirakilmiyor.java").read_bytes()
TEMIZ = (ORNEK / "temiz" / "T1_Finally.java").read_bytes()


def zip_yap(girdiler: dict[str, bytes], baglanti: str | None = None) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for ad, icerik in girdiler.items():
            z.writestr(ad, icerik)
        if baglanti:  # sembolik bağlantı girdisi
            bilgi = zipfile.ZipInfo(baglanti)
            bilgi.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(bilgi, "/etc/passwd")
    return tampon.getvalue()


def yukle(ad: str, icerik: bytes):
    return istemci.post("/api/analizler", files={"dosya": (ad, icerik)})


# ---------- zip yükleme ----------

def test_zip_analiz_edilir_ve_proje_adi_zipten_gelir():
    veri = zip_yap({
        "uygulama/app/src/Kokulu.java": KOKULU,
        "uygulama/app/src/Temiz.java": TEMIZ,
        "uygulama/README.md": b"okunmaz",
        "uygulama/gradlew": b"#!/bin/sh\nrm -rf /",   # betik: hiç açılmaz
    })
    cevap = yukle("uygulama.zip", veri)
    assert cevap.status_code == 200, cevap.text
    sonuc = cevap.json()
    assert sonuc["project"] == "uygulama"
    assert sonuc["files_scanned"] == 2
    assert [b["file"] for b in sonuc["findings"]] == ["uygulama/app/src/Kokulu.java"]


def test_zip_slip_reddedilir():
    cevap = yukle("kotu.zip", zip_yap({"../../disari/Kotu.java": KOKULU}))
    assert cevap.status_code == 400
    assert "klasör dışına" in cevap.json()["detail"]


def test_mutlak_yol_reddedilir():
    assert yukle("kotu.zip", zip_yap({"/etc/Kotu.java": KOKULU})).status_code == 400


def test_windows_mutlak_yol_reddedilir():
    assert yukle("kotu.zip", zip_yap({"C:/Windows/Kotu.java": KOKULU})).status_code == 400


def test_sembolik_baglanti_atlanir():
    cevap = yukle("baglanti.zip", zip_yap({"a/Temiz.java": TEMIZ}, baglanti="a/Sifre.java"))
    assert cevap.status_code == 200
    assert cevap.json()["files_scanned"] == 1


def test_bozuk_zip_reddedilir():
    cevap = yukle("bozuk.zip", b"bu bir zip degil")
    assert cevap.status_code == 400
    assert "geçerli bir zip" in cevap.json()["detail"]


def test_kaynak_kodu_olmayan_zip_reddedilir():
    assert yukle("bos.zip", zip_yap({"resim.png": b"\x89PNG"})).status_code == 400


def test_zip_bombasi_reddedilir(monkeypatch):
    monkeypatch.setattr(guvenlik, "EN_BUYUK_ACILMIS", 100_000)
    # 1 MB'lık sıfırlar sıkıştırılınca yalnızca ~1 KB tutar.
    veri = zip_yap({f"b/D{i}.java": b"0" * 1_000_000 for i in range(3)})
    assert len(veri) < 20_000
    cevap = yukle("bomba.zip", veri)
    assert cevap.status_code == 400
    assert "zip bombası" in cevap.json()["detail"]


def test_cok_fazla_girdi_reddedilir(monkeypatch):
    monkeypatch.setattr(guvenlik, "EN_FAZLA_GIRDI", 5)
    veri = zip_yap({f"d/{i}.txt": b"x" for i in range(10)})
    assert yukle("cok.zip", veri).status_code == 400


def test_buyuk_zip_reddedilir(monkeypatch):
    import server.main as ana
    monkeypatch.setattr(ana, "EN_BUYUK_ZIP", 1000)
    assert yukle("buyuk.zip", b"P" * 1001).status_code == 413


# ---------- GitHub ----------

@pytest.mark.parametrize("url", [
    "https://github.com/j4velin/Pedometer",
    "https://github.com/j4velin/Pedometer/",
    "https://github.com/j4velin/Pedometer.git",
    "https://www.github.com/j4velin/Pedometer",
])
def test_gecerli_github_adresleri(url):
    assert github.adresi_coz(url, "") == ("j4velin", "Pedometer", "main")


@pytest.mark.parametrize("url", [
    "http://github.com/a/b",                      # https değil
    "https://gitlab.com/a/b",                     # başka site
    "https://github.com.kotu.com/a/b",            # sahte alan adı
    "https://github.com/a",                       # depo yok
    "https://github.com/a/b/tree/main",           # fazla parça
    "https://127.0.0.1/a/b",                      # iç ağ
    "https://github.com/a/b?x=1",
])
def test_gecersiz_github_adresleri(url):
    cevap = istemci.post("/api/analizler/github", json={"url": url})
    assert cevap.status_code == 400


def test_gecersiz_dal_reddedilir():
    cevap = istemci.post("/api/analizler/github",
                         json={"url": "https://github.com/a/b", "dal": "../../x"})
    assert cevap.status_code == 400


def test_github_indirme_ve_analiz(monkeypatch):
    istenen = {}

    def sahte_indir(sahip, depo, dal, hedef):
        istenen.update(sahip=sahip, depo=depo, dal=dal)
        hedef.write_bytes(zip_yap({f"{depo}-{dal}/src/Kokulu.java": KOKULU}))

    monkeypatch.setattr(github, "indir", sahte_indir)
    cevap = istemci.post("/api/analizler/github",
                         json={"url": "https://github.com/ornek/Uygulama", "dal": "dev"})
    assert cevap.status_code == 200, cevap.text
    assert istenen == {"sahip": "ornek", "depo": "Uygulama", "dal": "dev"}
    sonuc = cevap.json()
    assert sonuc["project"] == "Uygulama"
    assert len(sonuc["findings"]) == 1


def test_github_bulunamadi(monkeypatch):
    def sahte_indir(*_):
        raise guvenlik.GuvenlikHatasi("Depo ya da dal bulunamadı (depo herkese açık olmalı).")

    monkeypatch.setattr(github, "indir", sahte_indir)
    cevap = istemci.post("/api/analizler/github", json={"url": "https://github.com/yok/yok"})
    assert cevap.status_code == 400
    assert "bulunamadı" in cevap.json()["detail"]
