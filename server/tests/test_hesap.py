"""Veritabanı ve giriş: kayıt, giriş, token, rol ve analizlerin sahipliği."""
from datetime import timedelta
from pathlib import Path

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from server_test_yardimci import TEST_SIFRESI, kullanici_ekle

from server import main, yonetim
from server.ayarlar import ayarlar
from server.main import app
from server.veritabani import Kullanici, OturumAc, simdi
from server.yetki import ALGORITMA, admin_gerekli

pytestmark = pytest.mark.gercek_giris

KOK = Path(__file__).resolve().parents[2]
KOKULU = KOK / "engine" / "tests" / "ornekler" / "wakelock" / "kokulu" / "K1_HicBirakilmiyor.java"
istemci = TestClient(app)


def kayit_ol(eposta="ayse@ornek.com", sifre="gizli-sifre-1", ad="Ayşe"):
    return istemci.post("/api/hesap/kayit", json={"ad": ad, "eposta": eposta, "sifre": sifre})


def baslik(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def giris_tokeni(eposta: str, sifre: str = TEST_SIFRESI) -> str:
    cevap = istemci.post("/api/hesap/giris", json={"eposta": eposta, "sifre": sifre})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()["token"]


def analiz_yukle(token: str) -> dict:
    cevap = istemci.post("/api/analizler", files={"dosya": (KOKULU.name, KOKULU.read_bytes())}, headers=baslik(token))
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


# --- Kayıt ----------------------------------------------------------------
def test_kayit_token_ve_kullanici_doner():
    cevap = kayit_ol()
    assert cevap.status_code == 201
    govde = cevap.json()
    assert govde["kullanici"] == {"id": govde["kullanici"]["id"], "ad": "Ayşe", "eposta": "ayse@ornek.com", "rol": "user"}
    assert istemci.get("/api/hesap/ben", headers=baslik(govde["token"])).json()["eposta"] == "ayse@ornek.com"


def test_sifre_duz_metin_saklanmaz():
    kayit_ol(sifre="gizli-sifre-1")
    with OturumAc() as oturum:
        k = oturum.query(Kullanici).one()
    assert "gizli-sifre-1" not in k.sifre_ozeti
    assert k.sifre_ozeti.startswith("$argon2")


def test_ayni_eposta_iki_kez_kayit_olamaz_buyuk_kucuk_harf_farketmez():
    assert kayit_ol(eposta="ayse@ornek.com").status_code == 201
    cevap = kayit_ol(eposta="AYSE@Ornek.com")
    assert cevap.status_code == 409
    assert "kayıtlı" in cevap.json()["detail"]


def test_kayit_kendini_admin_yapamaz():
    govde = {"ad": "Ali", "eposta": "ali@ornek.com", "sifre": "gizli-sifre-1", "rol": "admin"}
    cevap = istemci.post("/api/hesap/kayit", json=govde)
    assert cevap.json()["kullanici"]["rol"] == "user"


@pytest.mark.parametrize("govde", [
    {"ad": "Ali", "eposta": "ali@ornek.com", "sifre": "kisa"},           # şifre < 8
    {"ad": "Ali", "eposta": "e-posta-degil", "sifre": "gizli-sifre-1"},   # geçersiz e-posta
    {"ad": " ", "eposta": "ali@ornek.com", "sifre": "gizli-sifre-1"},     # boş ad
])
def test_gecersiz_kayit_422(govde):
    assert istemci.post("/api/hesap/kayit", json=govde).status_code == 422


# --- Giriş ----------------------------------------------------------------
def test_giris_basarili():
    kullanici_ekle("veli@ornek.com")
    token = giris_tokeni("VELI@ornek.com")   # e-posta büyük/küçük harf duyarsız
    assert istemci.get("/api/hesap/ben", headers=baslik(token)).json()["eposta"] == "veli@ornek.com"


@pytest.mark.parametrize("eposta,sifre", [("veli@ornek.com", "yanlis-sifre"), ("yok@ornek.com", TEST_SIFRESI)])
def test_yanlis_giris_ayni_mesaji_verir(eposta, sifre):
    kullanici_ekle("veli@ornek.com")
    cevap = istemci.post("/api/hesap/giris", json={"eposta": eposta, "sifre": sifre})
    assert cevap.status_code == 401
    assert cevap.json()["detail"] == "E-posta ya da şifre yanlış."


def test_devre_disi_hesap_giremez():
    kullanici_ekle("pasif@ornek.com", aktif=False)
    cevap = istemci.post("/api/hesap/giris", json={"eposta": "pasif@ornek.com", "sifre": TEST_SIFRESI})
    assert cevap.status_code == 403


# --- Token ----------------------------------------------------------------
def test_tokensiz_istek_401():
    assert istemci.get("/api/hesap/ben").status_code == 401
    assert istemci.get("/api/analizler/son").status_code == 401
    cevap = istemci.post("/api/analizler", files={"dosya": (KOKULU.name, KOKULU.read_bytes())})
    assert cevap.status_code == 401


def test_degistirilmis_token_reddedilir():
    kullanici_ekle("veli@ornek.com")
    token = giris_tokeni("veli@ornek.com")
    yuk = {"sub": "1", "exp": simdi() + timedelta(hours=1)}
    sahte = jwt.encode(yuk, "baska-bir-anahtar-0123456789-0123456789", algorithm=ALGORITMA)
    assert istemci.get("/api/hesap/ben", headers=baslik(sahte)).status_code == 401
    assert istemci.get("/api/hesap/ben", headers=baslik(token[:-2] + "xx")).status_code == 401


def test_suresi_dolmus_token_reddedilir():
    k = kullanici_ekle("veli@ornek.com")
    eski = jwt.encode({"sub": str(k.id), "exp": simdi() - timedelta(minutes=1)}, ayarlar().jwt_gizli_anahtar, algorithm=ALGORITMA)
    cevap = istemci.get("/api/hesap/ben", headers=baslik(eski))
    assert cevap.status_code == 401
    assert "süresi doldu" in cevap.json()["detail"]


# --- Analizlerin sahipliği ------------------------------------------------
def test_analiz_veritabaninda_kalir_ve_sahibine_aittir():
    kullanici_ekle("ayse@ornek.com")
    kullanici_ekle("veli@ornek.com")
    ayse, veli = giris_tokeni("ayse@ornek.com"), giris_tokeni("veli@ornek.com")
    sonuc = analiz_yukle(ayse)
    kimlik = sonuc["analysis_id"]

    assert istemci.get(f"/api/analizler/{kimlik}", headers=baslik(ayse)).json() == sonuc
    # Başkasının analizi görünmez, değiştirilemez
    assert istemci.get(f"/api/analizler/{kimlik}", headers=baslik(veli)).status_code == 404
    assert istemci.post(f"/api/analizler/{kimlik}/uyarilar/f1/duzeltme", headers=baslik(veli)).status_code == 404
    assert istemci.get("/api/analizler/son", headers=baslik(veli)).json() == {"analysis_id": None}
    assert istemci.get("/api/analizler/son", headers=baslik(ayse)).json() == {"analysis_id": kimlik}


def test_admin_her_analizi_gorebilir():
    kullanici_ekle("ayse@ornek.com")
    kullanici_ekle("admin@ornek.com", rol="admin")
    kimlik = analiz_yukle(giris_tokeni("ayse@ornek.com"))["analysis_id"]
    assert istemci.get(f"/api/analizler/{kimlik}", headers=baslik(giris_tokeni("admin@ornek.com"))).status_code == 200


def test_duzeltme_ve_yok_sayma_veritabanina_yazilir():
    kullanici_ekle("ayse@ornek.com")
    token = giris_tokeni("ayse@ornek.com")
    kimlik = analiz_yukle(token)["analysis_id"]
    kok = f"/api/analizler/{kimlik}/uyarilar/f1"
    assert istemci.put(f"{kok}/yok-say", headers=baslik(token)).status_code == 204
    assert istemci.post(f"{kok}/duzeltme", headers=baslik(token)).status_code == 204
    kayit = main.depo.getir(kimlik)   # yeni bir veritabanı oturumuyla okunur
    assert kayit.yok_sayilan == {"f1"} and kayit.uygulanan == {"f1"}


# --- Roller ---------------------------------------------------------------
def test_admin_gerekli():
    with pytest.raises(HTTPException) as hata:
        admin_gerekli(Kullanici(rol="user"))
    assert hata.value.status_code == 403
    admin = Kullanici(rol="admin")
    assert admin_gerekli(admin) is admin


def test_rol_token_yerine_veritabanindan_okunur():
    """Admin yapılan kullanıcı yeni token almadan admin olur."""
    kullanici_ekle("veli@ornek.com")
    token = giris_tokeni("veli@ornek.com")
    assert yonetim.main(["admin-yap", "veli@ornek.com"]) == 0
    assert istemci.get("/api/hesap/ben", headers=baslik(token)).json()["rol"] == "admin"
    assert yonetim.main(["kullanici-yap", "veli@ornek.com"]) == 0
    assert istemci.get("/api/hesap/ben", headers=baslik(token)).json()["rol"] == "user"


def test_yonetim_olmayan_eposta():
    assert yonetim.main(["admin-yap", "yok@ornek.com"]) == 1
