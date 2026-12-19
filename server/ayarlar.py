"""Sunucu ayarları (veritabanı adresi, JWT anahtarı...).

Ayarlar ortam değişkenlerinden ya da `server/.env` dosyasından okunur. `.env` depoya
girmez (gizli bilgiler içerir); örneği `server/.env.example` dosyasındadır.
Hiçbir ayar zorunlu değildir: `.env` yoksa sunucu geliştirme için güvenli varsayılanlarla
çalışır (SQLite dosyası, her açılışta yeni üretilen JWT anahtarı).
"""
import logging
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

SUNUCU = Path(__file__).resolve().parent

log = logging.getLogger("wattsmell")


class Ayarlar(BaseSettings):
    model_config = SettingsConfigDict(env_file=SUNUCU / ".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True)

    # Yayında PostgreSQL: postgresql+psycopg://kullanici:sifre@sunucu:5432/wattsmell
    # Boşsa geliştirme için server/wattsmell.db adında bir SQLite dosyası kullanılır.
    veritabani_url: str = f"sqlite:///{(SUNUCU / 'wattsmell.db').as_posix()}"

    # JWT'leri imzalayan gizli anahtar. Boşsa her açılışta rastgele üretilir
    # (geliştirmede sorun değil; yalnızca sunucu yeniden başlayınca tekrar giriş gerekir).
    jwt_gizli_anahtar: str = ""
    jwt_gecerlilik_dakika: int = 60 * 24   # 1 gün

    # Web arayüzünün adresleri (virgülle ayrılmış). Yayında sitenin adresi eklenir.
    cors_adresleri: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Web arayüzünün adresi: şifre sıfırlama e-postasındaki bağlantı buna göre kurulur.
    web_adresi: str = "http://localhost:5173"

    # Şifre sıfırlama e-postaları için SMTP (ör. Gmail: smtp.gmail.com, 587, uygulama şifresi).
    # SMTP_SUNUCU boşsa e-posta gönderilmez; bağlantı sunucu konsoluna yazılır (geliştirme).
    smtp_sunucu: str = ""
    smtp_port: int = 587
    smtp_kullanici: str = ""
    smtp_sifre: str = ""
    smtp_gonderen: str = ""      # boşsa smtp_kullanici
    smtp_gonderen_adi: str = "WattSmell"   # gelen kutusunda görünen gönderen adı
    sifirlama_gecerlilik_dakika: int = 60

    @property
    def cors_listesi(self) -> list[str]:
        return [a.strip() for a in self.cors_adresleri.split(",") if a.strip()]


@lru_cache
def ayarlar() -> Ayarlar:
    a = Ayarlar()
    if not a.jwt_gizli_anahtar:
        log.warning("JWT_GIZLI_ANAHTAR ayarlanmamış; geçici bir anahtar üretildi. Yayında mutlaka ayarlayın.")
        a.jwt_gizli_anahtar = secrets.token_urlsafe(48)
    return a
