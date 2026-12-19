"""E-postayla şifre sıfırlama: bağlantı isteği ve yeni şifre."""
import re
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from server import eposta
from server.main import app
from server.veritabani import OturumAc, SifreSifirlama, simdi
from server_test_yardimci import TEST_SIFRESI, kullanici_ekle

istemci = TestClient(app)
pytestmark = pytest.mark.gercek_giris


class _Kutu(list):
    """Gönderilen e-postalar: (alıcı, konu, düz metin); HTML hâlleri `html` listesinde."""
    def __init__(self):
        super().__init__()
        self.html: list[str | None] = []


@pytest.fixture
def gelen_kutusu(monkeypatch):
    kutu = _Kutu()

    def sahte(alici, konu, metin, html=None):
        kutu.append((alici, konu, metin))
        kutu.html.append(html)

    monkeypatch.setattr(eposta, "gonder", sahte)
    return kutu


def _token(metin: str) -> str:
    return re.search(r"/reset-password\?token=(\S+)", metin).group(1)


def _giris(sifre: str) -> int:
    return istemci.post("/api/hesap/giris", json={"eposta": "ali@ornek.com", "sifre": sifre}).status_code


def test_sifre_sifirlama_akisi(gelen_kutusu):
    kullanici_ekle("ali@ornek.com", ad="Ali")
    assert istemci.post("/api/hesap/sifre-unuttum", json={"eposta": "ALI@ornek.com"}).status_code == 204
    assert len(gelen_kutusu) == 1
    alici, konu, metin = gelen_kutusu[0]
    assert alici == "ali@ornek.com" and "şifre" in konu.lower() and "Merhaba Ali" in metin
    assert "http://localhost:5173/reset-password?token=" in metin
    token = _token(metin)
    html = gelen_kutusu.html[0]
    assert "Şifremi sıfırla</a>" in html and f"reset-password?token={token}" in html and "Merhaba Ali" in html

    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": token, "sifre": "yeni-sifre-123"}).status_code == 204
    assert _giris("yeni-sifre-123") == 200
    assert _giris(TEST_SIFRESI) == 401
    # Tek kullanımlık
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": token, "sifre": "baska-sifre-123"}).status_code == 400


def test_kayitli_olmayan_eposta_ayni_cevabi_alir(gelen_kutusu):
    kullanici_ekle("pasif@ornek.com", aktif=False)
    for e in ("yok@ornek.com", "pasif@ornek.com"):
        assert istemci.post("/api/hesap/sifre-unuttum", json={"eposta": e}).status_code == 204
    assert gelen_kutusu == []
    assert istemci.post("/api/hesap/sifre-unuttum", json={"eposta": "bozuk"}).status_code == 422


def test_yeni_baglanti_eskisini_de_gecersiz_kilar(gelen_kutusu):
    kullanici_ekle("ali@ornek.com")
    istemci.post("/api/hesap/sifre-unuttum", json={"eposta": "ali@ornek.com"})
    istemci.post("/api/hesap/sifre-unuttum", json={"eposta": "ali@ornek.com"})
    eski, yeni = (_token(m) for _, _, m in gelen_kutusu)
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": yeni, "sifre": "yeni-sifre-123"}).status_code == 204
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": eski, "sifre": "yeni-sifre-456"}).status_code == 400


def test_suresi_dolmus_ve_gecersiz_token(gelen_kutusu):
    kullanici_ekle("ali@ornek.com")
    istemci.post("/api/hesap/sifre-unuttum", json={"eposta": "ali@ornek.com"})
    token = _token(gelen_kutusu[0][2])
    with OturumAc.begin() as oturum:
        for k in oturum.query(SifreSifirlama):
            k.son_gecerlilik = simdi() - timedelta(minutes=1)
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": token, "sifre": "yeni-sifre-123"}).status_code == 400
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": "x" * 20, "sifre": "yeni-sifre-123"}).status_code == 400
    assert istemci.post("/api/hesap/sifre-sifirla", json={"token": token, "sifre": "kisa"}).status_code == 422


def test_smtp_yoksa_konsola_yazar(caplog):
    with caplog.at_level("WARNING", logger="wattsmell"):
        eposta.gonder("a@ornek.com", "Konu", "bağlantı burada")
    assert "bağlantı burada" in caplog.text


def test_smtp_ile_gonderir(monkeypatch):
    from server.ayarlar import ayarlar
    gonderilen = {}

    class SahteSmtp:
        def __init__(self, sunucu, port, timeout):
            gonderilen["adres"] = (sunucu, port)
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def starttls(self, context):
            gonderilen["tls"] = True
        def login(self, kullanici, sifre):
            gonderilen["giris"] = (kullanici, sifre)
        def send_message(self, mesaj):
            gonderilen["mesaj"] = mesaj

    a = ayarlar()
    monkeypatch.setattr(a, "smtp_sunucu", "smtp.ornek.com")
    monkeypatch.setattr(a, "smtp_kullanici", "bot@ornek.com")
    monkeypatch.setattr(a, "smtp_sifre", "uygulama-sifresi")
    monkeypatch.setattr(eposta.smtplib, "SMTP", SahteSmtp)
    eposta.gonder("ali@ornek.com", "Konu", "Gövde", "<p>Gövde</p>")
    assert gonderilen["adres"] == ("smtp.ornek.com", 587) and gonderilen["tls"]
    assert gonderilen["giris"] == ("bot@ornek.com", "uygulama-sifresi")
    assert gonderilen["mesaj"].get_body(("html",)).get_content().strip() == "<p>Gövde</p>"
    assert gonderilen["mesaj"]["To"] == "ali@ornek.com" and gonderilen["mesaj"]["From"] == "WattSmell <bot@ornek.com>"
