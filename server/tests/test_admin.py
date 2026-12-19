"""Admin Paneli uç noktaları: yetki, genel bakış, geri bildirim / değerlendirme listeleri ve kullanıcı yönetimi."""
import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.main import app
from server.yetki import gecerli_kullanici, token_uret
from server_test_yardimci import kullanici_ekle

KOK = Path(__file__).resolve().parents[2]
KOKULU_WL = (KOK / "apps" / "wakelock" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "wakelock"
             / "Senkronizasyon.kt").read_bytes()
KOKULU_KONUM = (KOK / "apps" / "konum" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "konum"
                / "KonumTakibi.kt").read_bytes()

istemci = TestClient(app)


def olarak(kullanici) -> None:
    app.dependency_overrides[gecerli_kullanici] = lambda: kullanici


def analiz(proje: str = "uygulama") -> tuple[str, dict]:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("a/Senkronizasyon.kt", KOKULU_WL)
        z.writestr("a/KonumTakibi.kt", KOKULU_KONUM)
    sonuc = istemci.post("/api/analizler", files={"dosya": (f"{proje}.zip", tampon.getvalue())}).json()
    return sonuc["analysis_id"], {u["smell"]: u for u in sonuc["findings"]}


@pytest.fixture
def admin():
    a = kullanici_ekle("admin@ornek.com", rol="admin", ad="Yönetici")
    return a


def test_admin_olmayan_giremez():
    for yol in ("/ozet", "/geri-bildirimler", "/degerlendirmeler", "/kullanicilar"):
        assert istemci.get(f"/api/admin{yol}").status_code == 403
    assert istemci.patch("/api/admin/kullanicilar/1", json={"rol": "admin"}).status_code == 403


def test_bos_ozet(admin):
    olarak(admin)
    ozet = istemci.get("/api/admin/ozet").json()
    assert ozet["kullanici_sayisi"] == 2 and ozet["analiz_sayisi"] == 0
    assert ozet["yanlis_alarm_orani"] is None and ozet["memnuniyet"] is None and ozet["puan_sayisi"] == 0
    assert {k["koku"] for k in ozet["kural_isabeti"]} == {"wakelock", "location", "sensor"}
    assert all(k["dogruluk"] is None and k["oy_sayisi"] == 0 for k in ozet["kural_isabeti"])


def test_ozet_ve_listeler(admin):
    kimlik, u = analiz("hava-durumu")
    adres = f"/api/analizler/{kimlik}/uyarilar"
    istemci.put(f"{adres}/{u['wakelock']['id']}/geri-bildirim", json={"oy": "up"})
    istemci.put(f"{adres}/{u['location']['id']}/geri-bildirim",
                json={"oy": "down", "neden": "baska_yerde", "aciklama": "onPause'da kapatılıyor"})
    istemci.put(f"/api/analizler/{kimlik}/puan", json={"yildiz": 4, "yorum": "Güzel"})

    olarak(admin)
    ozet = istemci.get("/api/admin/ozet").json()
    assert ozet["analiz_sayisi"] == 1
    assert ozet["yanlis_alarm_orani"] == 0.5
    assert ozet["memnuniyet"] == 4.0 and ozet["puan_sayisi"] == 1
    kural = {k["koku"]: k for k in ozet["kural_isabeti"]}
    assert kural["wakelock"]["dogruluk"] == 1.0
    assert kural["location"]["dogruluk"] == 0.0
    assert kural["location"]["nedenler"]["baska_yerde"] == 1
    assert kural["location"]["nedenler"]["belirtilmedi"] == 0

    satirlar = istemci.get("/api/admin/geri-bildirimler").json()
    assert len(satirlar) == 2
    yanlis = istemci.get("/api/admin/geri-bildirimler", params={"oy": "down"}).json()
    assert len(yanlis) == 1
    s = yanlis[0]
    assert (s["analiz_id"], s["uyari_id"], s["proje"], s["eposta"]) == (
        kimlik, u["location"]["id"], "hava-durumu", "test@ornek.com")
    assert (s["dosya"], s["satir"]) == (u["location"]["file"], u["location"]["line"])
    assert (s["neden"], s["aciklama"], s["koku"]) == ("baska_yerde", "onPause'da kapatılıyor", "location")
    assert len(istemci.get("/api/admin/geri-bildirimler", params={"koku": "wakelock"}).json()) == 1
    assert istemci.get("/api/admin/geri-bildirimler", params={"oy": "belki"}).status_code == 422

    puanlar = istemci.get("/api/admin/degerlendirmeler").json()
    assert [(p["yildiz"], p["yorum"], p["proje"]) for p in puanlar] == [(4, "Güzel", "hava-durumu")]


def test_kullanici_listesi(admin):
    analiz()
    olarak(admin)
    liste = {k["eposta"]: k for k in istemci.get("/api/admin/kullanicilar").json()}
    assert liste["test@ornek.com"]["analiz_sayisi"] == 1 and liste["test@ornek.com"]["proje_sayisi"] == 1
    assert liste["admin@ornek.com"]["rol"] == "admin" and liste["admin@ornek.com"]["analiz_sayisi"] == 0


def test_rol_ve_durum_degistir(admin):
    k = kullanici_ekle("ali@ornek.com")
    olarak(admin)
    adres = f"/api/admin/kullanicilar/{k.id}"
    cevap = istemci.patch(adres, json={"rol": "admin"})
    assert cevap.status_code == 200 and cevap.json()["rol"] == "admin"
    cevap = istemci.patch(adres, json={"aktif": False})
    assert cevap.status_code == 200 and cevap.json()["aktif"] is False
    assert istemci.patch(adres, json={"rol": "kral"}).status_code == 422
    assert istemci.patch("/api/admin/kullanicilar/9999", json={"rol": "user"}).status_code == 404


def test_kendini_degistiremez_son_admin_kalkmaz(admin):
    olarak(admin)
    assert istemci.patch(f"/api/admin/kullanicilar/{admin.id}", json={"rol": "user"}).status_code == 400

    # Başka bir admin, tek aktif admini kaldıramaz… ama ikinci admin varken kaldırabilir
    pasif = kullanici_ekle("pasif@ornek.com", rol="admin", aktif=False)
    olarak(pasif)   # (override; gerçekte pasif kullanıcı giriş yapamaz, burada yalnızca kural sınanıyor)
    assert istemci.patch(f"/api/admin/kullanicilar/{admin.id}", json={"aktif": False}).json()["detail"] == \
        "Son aktif admin kaldırılamaz."
    ikinci = kullanici_ekle("ikinci@ornek.com", rol="admin")
    olarak(ikinci)
    assert istemci.patch(f"/api/admin/kullanicilar/{admin.id}", json={"rol": "user"}).status_code == 200


def test_admin_yeni_kullanici_ve_admin_ekler(admin):
    adres = "/api/admin/kullanicilar"
    govde = {"ad": "Zeynep", "eposta": "Zeynep@Ornek.com", "sifre": "gecici-sifre-1", "rol": "admin"}
    assert istemci.post(adres, json=govde).status_code == 403          # admin olmayan ekleyemez

    olarak(admin)
    cevap = istemci.post(adres, json=govde)
    assert cevap.status_code == 201
    yeni = cevap.json()
    assert (yeni["eposta"], yeni["rol"], yeni["aktif"], yeni["son_giris"]) == ("zeynep@ornek.com", "admin", True, None)
    assert istemci.post(adres, json=govde).status_code == 409          # aynı e-posta

    # Rol verilmezse "user"; hatalı alanlar 422
    assert istemci.post(adres, json={**govde, "eposta": "ali@ornek.com", "rol": None}).status_code == 422
    assert istemci.post(adres, json={"ad": "Ali", "eposta": "ali@ornek.com", "sifre": "gecici-sifre-1"}).json()["rol"] == "user"
    assert istemci.post(adres, json={**govde, "eposta": "x@ornek.com", "rol": "kral"}).status_code == 422
    assert istemci.post(adres, json={**govde, "eposta": "y@ornek.com", "sifre": "kisa"}).status_code == 422


@pytest.mark.gercek_giris
def test_admin_ekledigi_kullanici_giris_yapabilir():
    admin = kullanici_ekle("admin@ornek.com", rol="admin")
    baslik = {"Authorization": f"Bearer {token_uret(admin.id)}"}
    govde = {"ad": "Zeynep", "eposta": "zeynep@ornek.com", "sifre": "gecici-sifre-1", "rol": "admin"}
    assert istemci.post("/api/admin/kullanicilar", json=govde, headers=baslik).status_code == 201
    giris = istemci.post("/api/hesap/giris", json={"eposta": "zeynep@ornek.com", "sifre": "gecici-sifre-1"})
    assert giris.status_code == 200 and giris.json()["kullanici"]["rol"] == "admin"


@pytest.mark.gercek_giris
def test_devre_disi_kullanici_giremez():
    admin = kullanici_ekle("admin@ornek.com", rol="admin")
    ali = kullanici_ekle("ali@ornek.com")
    baslik = {"Authorization": f"Bearer {token_uret(ali.id)}"}
    assert istemci.get("/api/hesap/ben", headers=baslik).status_code == 200
    yonetici = {"Authorization": f"Bearer {token_uret(admin.id)}"}
    assert istemci.patch(f"/api/admin/kullanicilar/{ali.id}", json={"aktif": False}, headers=yonetici).status_code == 200
    assert istemci.get("/api/hesap/ben", headers=baslik).status_code == 401


def test_admin_baskasinin_analizini_degistiremez(admin):
    kimlik, u = analiz()
    olarak(admin)
    uyari = u["wakelock"]["id"]
    assert istemci.get(f"/api/analizler/{kimlik}").status_code == 200
    assert istemci.post(f"/api/analizler/{kimlik}/uyarilar/{uyari}/duzeltme").status_code == 403
    assert istemci.put(f"/api/analizler/{kimlik}/uyarilar/{uyari}/yok-say").status_code == 403
    assert istemci.put(f"/api/analizler/{kimlik}/puan", json={"yildiz": 1}).status_code == 403
