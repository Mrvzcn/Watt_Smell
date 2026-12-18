"""Veritabanı bağlantısı ve tablolar (SQLAlchemy).

Tablolar burada tanımlanır; veritabanındaki karşılıkları Alembic migration'larıyla
oluşturulur (server/migrations). Laravel'deki Eloquent model + migration ikilisinin karşılığı.
"""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from server.ayarlar import ayarlar


def simdi() -> datetime:
    return datetime.now(timezone.utc)


class Taban(DeclarativeBase):
    pass


class Kullanici(Taban):
    __tablename__ = "kullanicilar"

    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(100))
    eposta: Mapped[str] = mapped_column(String(254), unique=True, index=True)   # hep küçük harf
    sifre_ozeti: Mapped[str] = mapped_column(String(255))   # şifrenin kendisi asla saklanmaz
    rol: Mapped[str] = mapped_column(String(10), default="user")   # "user" | "admin"
    aktif: Mapped[bool] = mapped_column(Boolean, default=True)
    olusturulma: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=simdi)
    son_giris: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Proje(Taban):
    """Bir kullanıcının projesi. Aynı adla (zip adı / depo adı) yapılan analizler aynı projeye eklenir."""

    __tablename__ = "projeler"
    __table_args__ = (UniqueConstraint("sahip_id", "ad", name="uq_projeler_sahip_ad"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    sahip_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    ad: Mapped[str] = mapped_column(String(200))
    kaynak_turu: Mapped[str] = mapped_column(String(10))   # "yukleme" | "github" (son analize göre)
    kaynak: Mapped[str] = mapped_column(String(300))       # "uygulama.zip" ya da "github.com/sahip/depo"
    olusturulma: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=simdi)


class AnalizKaydi(Taban):
    __tablename__ = "analizler"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)   # "a_..." (sonuc.analysis_id)
    sahip_id: Mapped[int] = mapped_column(ForeignKey("kullanicilar.id", ondelete="CASCADE"), index=True)
    proje_id: Mapped[int] = mapped_column(ForeignKey("projeler.id", ondelete="CASCADE"), index=True)
    olusturulma: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=simdi, index=True)
    kaynak_turu: Mapped[str] = mapped_column(String(10), default="yukleme")   # "yukleme" | "github"
    kaynak: Mapped[str] = mapped_column(String(300), default="")             # "uygulama.zip", "github.com/a/b · main"
    diller: Mapped[list] = mapped_column(JSON, default=list)                  # ["Java", "Kotlin"]
    # Listeler ve panolar her seferinde büyük sonuç JSON'unu okumasın diye özet sayılar ayrıca tutulur.
    uyari_sayisi: Mapped[int] = mapped_column(Integer, default=0)
    koku_dagilimi: Mapped[dict] = mapped_column(JSON, default=dict)           # {"wakelock": 2, "sensor": 1}
    sonuc: Mapped[dict] = mapped_column(JSON)                 # ortak veri biçimindeki sonuç
    dosyalar: Mapped[dict] = mapped_column(JSON)              # uyarı çıkan dosyaların metni
    uygulanan: Mapped[list] = mapped_column(JSON, default=list)
    yok_sayilan: Mapped[list] = mapped_column(JSON, default=list)
    # Not: dosya metinleri büyük olabilir; PostgreSQL'de JSON sütunu bunları sorunsuz taşır.


def motor_olustur(url: str):
    # SQLite, bağlantının farklı iş parçacıklarından kullanılmasına izin versin diye.
    ek = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=ek, pool_pre_ping=True)


motor = motor_olustur(ayarlar().veritabani_url)
OturumAc = sessionmaker(bind=motor, expire_on_commit=False)

