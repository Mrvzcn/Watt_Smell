"""Sunucu testlerinin ortak hazırlığı.

- Testler geliştirme veritabanına dokunmaz: her test oturumu geçici bir SQLite dosyası
  kullanır ve her test boş tablolarla başlar.
- Analiz testlerinde giriş adımı tekrar tekrar yazılmasın diye istekler "test@ornek.com"
  kullanıcısıyla yapılmış sayılır (gecerli_kullanici bağımlılığı bu kullanıcıyı döndürür).
  Girişin kendisini sınayan testler `@pytest.mark.gercek_giris` ile işaretlenir; onlarda
  gerçek token akışı çalışır (test_hesap.py).
"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Sunucu modülleri içe aktarılmadan ÖNCE ayarlanmalı (veritabanı bağlantısı açılışta kurulur).
_gecici = Path(tempfile.mkdtemp(prefix="wattsmell_test_"))
os.environ["VERITABANI_URL"] = f"sqlite:///{(_gecici / 'test.db').as_posix()}"
os.environ["JWT_GIZLI_ANAHTAR"] = "test-anahtari-yalnizca-testlerde-kullanilir-0123456789"

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from server.main import app  # noqa: E402
from server.veritabani import Taban, motor  # noqa: E402
from server.yetki import gecerli_kullanici  # noqa: E402
from server_test_yardimci import kullanici_ekle  # noqa: E402



def pytest_configure(config):
    config.addinivalue_line("markers", "gercek_giris: giriş adımını taklit etme, gerçek token kullan")


@pytest.fixture(autouse=True)
def temiz_veritabani(request):
    Taban.metadata.drop_all(motor)
    Taban.metadata.create_all(motor)
    if request.node.get_closest_marker("gercek_giris") is None:
        kullanici = kullanici_ekle("test@ornek.com")
        app.dependency_overrides[gecerli_kullanici] = lambda: kullanici
    yield
    app.dependency_overrides.clear()
