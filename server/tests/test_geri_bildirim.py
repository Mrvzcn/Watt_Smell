"""Geri bildirim ("Doğru mu?") ve analiz puanı uç noktaları."""
import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from server.main import app
from server.yetki import gecerli_kullanici
from server_test_yardimci import kullanici_ekle

KOK = Path(__file__).resolve().parents[2]
KOKULU_WL = (KOK / "apps" / "wakelock" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "wakelock"
             / "Senkronizasyon.kt").read_bytes()
KOKULU_KONUM = (KOK / "apps" / "konum" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "konum"
                / "KonumTakibi.kt").read_bytes()

istemci = TestClient(app)


def analiz() -> tuple[str, dict[str, str]]:
    """İki uyarılı (wakelock + location) bir analiz yapar; (kimlik, {koku: uyari_id}) döndürür."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("a/Senkronizasyon.kt", KOKULU_WL)
        z.writestr("a/KonumTakibi.kt", KOKULU_KONUM)
    sonuc = istemci.post("/api/analizler", files={"dosya": ("uygulama.zip", tampon.getvalue())}).json()
    return sonuc["analysis_id"], {u["smell"]: u["id"] for u in sonuc["findings"]}


def oy(kimlik: str, uyari: str, deger: str | None):
    adres = f"/api/analizler/{kimlik}/uyarilar/{uyari}/geri-bildirim"
    return istemci.delete(adres) if deger is None else istemci.put(adres, json={"oy": deger})


def test_bos_geri_bildirim():
    kimlik, _ = analiz()
    assert istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json() == {"oylar": {}, "nedenler": {}, "puan": None}


def test_oy_ver_degistir_geri_al():
    kimlik, u = analiz()
    assert oy(kimlik, u["wakelock"], "up").status_code == 204
    assert oy(kimlik, u["location"], "down").status_code == 204
    adres = f"/api/analizler/{kimlik}/geri-bildirim"
    assert istemci.get(adres).json()["oylar"] == {u["wakelock"]: "up", u["location"]: "down"}

    assert oy(kimlik, u["location"], "up").status_code == 204       # fikrini değiştirdi
    assert oy(kimlik, u["wakelock"], None).status_code == 204       # oyunu geri aldı
    assert istemci.get(adres).json()["oylar"] == {u["location"]: "up"}
    assert oy(kimlik, u["wakelock"], None).status_code == 204       # olmayan oyu geri almak sorun değil


def test_gecersiz_oy_ve_uyari():
    kimlik, u = analiz()
    assert oy(kimlik, u["wakelock"], "belki").status_code == 422
    assert oy(kimlik, "f99", "up").status_code == 404
    assert oy("a_yok", "f1", "up").status_code == 404


def test_puan_ver_ve_guncelle():
    kimlik, _ = analiz()
    adres = f"/api/analizler/{kimlik}/puan"
    assert istemci.put(adres, json={"yildiz": 4, "yorum": "  Faydalı oldu  "}).status_code == 204
    assert istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json()["puan"] == {"yildiz": 4, "yorum": "Faydalı oldu"}
    assert istemci.put(adres, json={"yildiz": 5}).status_code == 204
    assert istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json()["puan"] == {"yildiz": 5, "yorum": ""}


def test_gecersiz_puan():
    kimlik, _ = analiz()
    adres = f"/api/analizler/{kimlik}/puan"
    for govde in ({"yildiz": 0}, {"yildiz": 6}, {"yildiz": 3, "yorum": "x" * 1001}):
        assert istemci.put(adres, json=govde).status_code == 422


def test_pano_dogrulugu_tum_oylardan_hesaplar():
    assert istemci.get("/api/pano").json()["dogruluk"] is None
    kimlik, u = analiz()
    oy(kimlik, u["wakelock"], "up")
    oy(kimlik, u["location"], "down")

    # Başka bir kullanıcının oyu da aracın isabetine sayılır
    baska = kullanici_ekle("baska@ornek.com")
    app.dependency_overrides[gecerli_kullanici] = lambda: baska
    kimlik2, u2 = analiz()
    oy(kimlik2, u2["wakelock"], "up")

    pano = istemci.get("/api/pano").json()
    assert pano["geri_bildirim_sayisi"] == 3
    assert abs(pano["dogruluk"] - 2 / 3) < 1e-9


def test_baskasinin_analizine_oy_verilemez():
    kimlik, u = analiz()
    baska = kullanici_ekle("baska@ornek.com")
    app.dependency_overrides[gecerli_kullanici] = lambda: baska
    assert oy(kimlik, u["wakelock"], "up").status_code == 404
    assert istemci.put(f"/api/analizler/{kimlik}/puan", json={"yildiz": 1}).status_code == 404

    # Admin görebilir ama oylayamaz
    admin = kullanici_ekle("admin@ornek.com", rol="admin")
    app.dependency_overrides[gecerli_kullanici] = lambda: admin
    assert istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").status_code == 200
    assert oy(kimlik, u["wakelock"], "up").status_code == 403


def test_yanlis_oyuna_neden_ve_aciklama():
    kimlik, u = analiz()
    adres = f"/api/analizler/{kimlik}/uyarilar/{u['location']}/geri-bildirim"
    govde = {"oy": "down", "neden": "bilincli", "aciklama": "  Navigasyon ekranı, bilerek açık  "}
    assert istemci.put(adres, json=govde).status_code == 204
    gb = istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json()
    assert gb["nedenler"] == {u["location"]: {"neden": "bilincli", "aciklama": "Navigasyon ekranı, bilerek açık"}}

    # Nedensiz yanlış oyu da geçerli
    assert oy(kimlik, u["wakelock"], "down").status_code == 204
    gb = istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json()
    assert gb["nedenler"][u["wakelock"]] == {"neden": None, "aciklama": ""}

    # "Doğru" oyuna dönünce neden temizlenir
    assert istemci.put(adres, json={"oy": "up", "neden": "diger", "aciklama": "x"}).status_code == 204
    gb = istemci.get(f"/api/analizler/{kimlik}/geri-bildirim").json()
    assert u["location"] not in gb["nedenler"]


def test_gecersiz_neden_ve_uzun_aciklama():
    kimlik, u = analiz()
    adres = f"/api/analizler/{kimlik}/uyarilar/{u['location']}/geri-bildirim"
    assert istemci.put(adres, json={"oy": "down", "neden": "canim_istedi"}).status_code == 422
    assert istemci.put(adres, json={"oy": "down", "neden": "diger", "aciklama": "x" * 501}).status_code == 422
