"""WattSmell sunucusu (Görev 9, Görev 18).

Web arayüzünden gelen kodu analiz motoruna (engine/) verir ve sonucu ortak veri
biçiminde (docs/veri-bicimi.md, sürüm 1.0) JSON olarak döndürür.

Kaynak üç şekilde gelebilir:
- tek bir .java / .kt dosyası
- Android projesinin .zip dosyası
- herkese açık bir GitHub deposunun adresi

GÜVENLİK: Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz. Motor dosyaları
yalnızca metin olarak okur. Zip'ler server/guvenlik.py ile kontrol edilerek açılır.
Her şey geçici bir klasörde yapılır ve analiz biter bitmez silinir.

Çalıştırma (depo kökünden):
    uvicorn server.main:app --reload
Deneme sayfası: http://127.0.0.1:8000/docs
"""
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine.analiz import MOTOR_SURUMU, analiz_et
from engine.parser import DILLER
from server import github
from server.guvenlik import EN_BUYUK_ZIP, GuvenlikHatasi, zip_ac

EN_BUYUK_KAYNAK = 1 * 1024 * 1024   # tek .java / .kt dosyası
KAYNAK_UZANTILARI = set(DILLER)     # {".java", ".kt"}

app = FastAPI(
    title="WattSmell API",
    description="Android kodundaki enerji kokularını bulan analiz motorunun web arayüzü.",
    version="0.2.0",
)

# Web arayüzü (Vite) farklı bir portta çalışıyor; tarayıcı bu adreslerden gelen
# isteklere izin versin diye CORS ayarı gerekir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class GithubIstegi(BaseModel):
    url: str
    dal: str = "main"


@app.get("/api/saglik")
def saglik() -> dict:
    """Sunucu ayakta mı? Yayına alırken (Görev 27) de bu adres kontrol edilir."""
    return {"durum": "ok", "motor_surumu": MOTOR_SURUMU}


def _oku_sinirli(dosya: UploadFile, sinir: int) -> bytes:
    # Sınırdan bir bayt fazla oku: fazlası varsa dosya çok büyük demektir.
    icerik = dosya.file.read(sinir + 1)
    if len(icerik) > sinir:
        raise HTTPException(413, f"Dosya çok büyük (en fazla {sinir // (1024 * 1024)} MB).")
    if not icerik.strip():
        raise HTTPException(400, "Dosya boş.")
    return icerik


def _zipten_analiz(zip_yolu: Path, klasor: Path, proje: str) -> dict:
    kaynak = klasor / "kaynak"
    kaynak.mkdir()
    try:
        sayi = zip_ac(zip_yolu, kaynak)
    except GuvenlikHatasi as e:
        raise HTTPException(400, str(e)) from None
    if sayi == 0:
        raise HTTPException(400, "Zip içinde hiç .java ya da .kt dosyası yok.")
    return analiz_et(kaynak, proje=proje)


@app.post("/api/analizler")
def analiz_baslat(
    dosya: UploadFile = File(..., description="Analiz edilecek .zip, .java ya da .kt dosyası"),
) -> dict:
    """Yüklenen dosyayı analiz eder ve sonucu ortak veri biçiminde döndürür.

    Proje adı dosya adından alınır (KonumTakibi.kt -> KonumTakibi, uygulama.zip -> uygulama).
    """
    # Yalnızca dosya adını al: "../../etc/passwd" gibi yollar tek bir ada indirgenir.
    ad = Path((dosya.filename or "").replace("\\", "/")).name
    uzanti = Path(ad).suffix.lower()
    proje = Path(ad).stem

    with tempfile.TemporaryDirectory(prefix="wattsmell_") as gecici:
        klasor = Path(gecici)
        if uzanti == ".zip":
            zip_yolu = klasor / "yuklenen.zip"
            zip_yolu.write_bytes(_oku_sinirli(dosya, EN_BUYUK_ZIP))
            return _zipten_analiz(zip_yolu, klasor, proje)
        if uzanti in KAYNAK_UZANTILARI:
            yol = klasor / ad
            yol.write_bytes(_oku_sinirli(dosya, EN_BUYUK_KAYNAK))
            return analiz_et(yol, proje=proje)
    raise HTTPException(400, "Yalnızca .zip, .java ve .kt dosyaları kabul edilir.")


@app.post("/api/analizler/github")
def github_analiz(istek: GithubIstegi) -> dict:
    """Herkese açık bir GitHub deposunu indirir ve analiz eder. Proje adı depo adıdır."""
    try:
        sahip, depo, dal = github.adresi_coz(istek.url, istek.dal)
    except GuvenlikHatasi as e:
        raise HTTPException(400, str(e)) from None

    with tempfile.TemporaryDirectory(prefix="wattsmell_") as gecici:
        klasor = Path(gecici)
        zip_yolu = klasor / "depo.zip"
        try:
            github.indir(sahip, depo, dal, zip_yolu)
        except GuvenlikHatasi as e:
            raise HTTPException(400, str(e)) from None
        return _zipten_analiz(zip_yolu, klasor, depo)
