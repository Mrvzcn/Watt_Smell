"""Projelerim, Analiz Geçmişi ve Dashboard uç noktaları (server/ozet.py)."""
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from server import geri_bildirim, github, ozet
from server.main import app
from server.veritabani import OturumAc
from server.yetki import gecerli_kullanici
from server_test_yardimci import kullanici_ekle

KOK = Path(__file__).resolve().parents[2]
KOKULU_WL = (KOK / "apps" / "wakelock" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "wakelock"
             / "Senkronizasyon.kt").read_bytes()
KOKULU_KONUM = (KOK / "apps" / "konum" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "konum"
                / "KonumTakibi.kt").read_bytes()
KOKULU_JAVA = (KOK / "engine" / "tests" / "ornekler" / "wakelock" / "kokulu" / "K1_HicBirakilmiyor.java").read_bytes()
TEMIZ_JAVA = (KOK / "engine" / "tests" / "ornekler" / "wakelock" / "temiz" / "T1_Finally.java").read_bytes()

istemci = TestClient(app)


def zip_yukle(ad: str, dosyalar: dict[str, bytes]) -> dict:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for yol, icerik in dosyalar.items():
            z.writestr(yol, icerik)
    cevap = istemci.post("/api/analizler", files={"dosya": (ad, tampon.getvalue())})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_bos_hesap():
    assert istemci.get("/api/projeler").json() == []
    assert istemci.get("/api/analizler").json() == []
    pano = istemci.get("/api/pano").json()
    assert pano["proje_sayisi"] == 0 and pano["analiz_sayisi"] == 0 and pano["son_analizler"] == []
    assert pano["dagilim"] == {"wakelock": 0, "location": 0, "sensor": 0}


def test_ayni_adli_analizler_ayni_projede_toplanir():
    ilk = zip_yukle("uygulama.zip", {"a/Senkronizasyon.kt": KOKULU_WL, "a/KonumTakibi.kt": KOKULU_KONUM})
    ikinci = zip_yukle("uygulama.zip", {"a/Senkronizasyon.kt": KOKULU_WL})
    zip_yukle("baska.zip", {"b/Kokulu.java": KOKULU_JAVA})

    projeler = istemci.get("/api/projeler").json()
    assert [p["ad"] for p in projeler] == ["baska", "uygulama"]   # son analizi en yeni olan başta
    uygulama = projeler[1]
    assert uygulama["analiz_sayisi"] == 2
    assert uygulama["kaynak_turu"] == "yukleme" and uygulama["kaynak"] == "uygulama.zip"
    assert uygulama["diller"] == ["Kotlin"]
    assert uygulama["son_analiz_id"] == ikinci["analysis_id"]
    assert uygulama["acik_koku"] == 1   # son analizde yalnızca WakeLock uyarısı var

    gecmis = istemci.get("/api/analizler", params={"proje": "uygulama"}).json()
    assert [a["id"] for a in gecmis] == [ikinci["analysis_id"], ilk["analysis_id"]]
    assert [a["sira"] for a in gecmis] == [2, 1]
    assert [a["uyari_sayisi"] for a in gecmis] == [1, 2]


def test_acik_koku_duzeltilen_ve_yok_sayilanlari_dusmez():
    sonuc = zip_yukle("uygulama.zip", {"a/Senkronizasyon.kt": KOKULU_WL, "a/KonumTakibi.kt": KOKULU_KONUM})
    uyarilar = {u["smell"]: u["id"] for u in sonuc["findings"]}
    kok = f"/api/analizler/{sonuc['analysis_id']}/uyarilar"
    assert istemci.post(f"{kok}/{uyarilar['wakelock']}/duzeltme").status_code == 204
    assert istemci.put(f"{kok}/{uyarilar['location']}/yok-say").status_code == 204

    assert istemci.get("/api/projeler").json()[0]["acik_koku"] == 0
    assert istemci.get("/api/analizler").json()[0]["duzeltilen"] == 1


def test_github_kaynagi_ve_dal_bilgisi(monkeypatch):
    def sahte_indir(sahip, depo, dal, hedef):
        tampon = io.BytesIO()
        with zipfile.ZipFile(tampon, "w") as z:
            z.writestr(f"{depo}-{dal}/src/Temiz.java", TEMIZ_JAVA)
        hedef.write_bytes(tampon.getvalue())

    monkeypatch.setattr(github, "indir", sahte_indir)
    cevap = istemci.post("/api/analizler/github", json={"url": "https://github.com/ornek/Uygulama", "dal": "dev"})
    assert cevap.status_code == 200, cevap.text

    proje = istemci.get("/api/projeler").json()[0]
    assert proje["kaynak_turu"] == "github" and proje["kaynak"] == "github.com/ornek/Uygulama"
    assert proje["diller"] == ["Java"] and proje["acik_koku"] == 0
    assert istemci.get("/api/analizler").json()[0]["kaynak"] == "github.com/ornek/Uygulama · dev"


def test_pano():
    zip_yukle("uygulama.zip", {"a/Senkronizasyon.kt": KOKULU_WL, "a/KonumTakibi.kt": KOKULU_KONUM})
    son = zip_yukle("uygulama.zip", {"a/Senkronizasyon.kt": KOKULU_WL})
    zip_yukle("baska.zip", {"b/Kokulu.java": KOKULU_JAVA})
    istemci.post(f"/api/analizler/{son['analysis_id']}/uyarilar/f1/duzeltme")

    pano = istemci.get("/api/pano").json()
    assert pano["proje_sayisi"] == 2 and pano["bu_ay_proje"] == 2
    assert pano["analiz_sayisi"] == 3 and pano["bu_ay_analiz"] == 3
    # Her projenin SON analizine göre: uygulama (1 wakelock) + baska (1 wakelock)
    assert pano["koku_sayisi"] == 2 and pano["duzeltilen"] == 1
    assert pano["dagilim"] == {"wakelock": 2, "location": 0, "sensor": 0}
    assert len(pano["son_analizler"]) == 3 and pano["son_analizler"][0]["proje"] == "baska"


def test_bu_ay_sayilari_ay_basindan_itibaren():
    zip_yukle("uygulama.zip", {"a/Kokulu.java": KOKULU_JAVA})
    with OturumAc() as oturum:
        gelecek_ay = ozet.pano(oturum, 1, datetime(2999, 1, 15, tzinfo=timezone.utc), geri_bildirim.isabet(oturum))
    assert gelecek_ay.analiz_sayisi == 1 and gelecek_ay.bu_ay_analiz == 0 and gelecek_ay.bu_ay_proje == 0


def test_baskasinin_projeleri_gorunmez():
    zip_yukle("uygulama.zip", {"a/Kokulu.java": KOKULU_JAVA})
    baska = kullanici_ekle("baska@ornek.com")
    app.dependency_overrides[gecerli_kullanici] = lambda: baska
    assert istemci.get("/api/projeler").json() == []
    assert istemci.get("/api/analizler").json() == []
    assert istemci.get("/api/pano").json()["analiz_sayisi"] == 0
    # Aynı adla kendi projesini açabilir
    zip_yukle("uygulama.zip", {"a/Kokulu.java": KOKULU_JAVA})
    assert istemci.get("/api/projeler").json()[0]["analiz_sayisi"] == 1


def test_giris_gerekir():
    app.dependency_overrides.clear()
    for adres in ("/api/projeler", "/api/analizler", "/api/pano"):
        assert istemci.get(adres).status_code == 401
