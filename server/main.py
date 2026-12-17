"""WattSmell sunucusu (Görev 9).

Web arayüzünden yüklenen kod dosyasını analiz motoruna (engine/) verir ve sonucu
ortak veri biçiminde (docs/veri-bicimi.md, sürüm 1.0) JSON olarak döndürür.

GÜVENLİK: Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz. Motor dosyayı
yalnızca metin olarak okur. Dosya geçici bir klasöre yazılır ve analiz biter bitmez
silinir.

Şimdilik yalnızca tek bir .java ya da .kt dosyası kabul edilir. Zip yükleme, GitHub
adresinden indirme ve daha sıkı güvenlik kontrolleri Görev 18'in işidir.

Çalıştırma (depo kökünden):
    uvicorn server.main:app --reload
Deneme sayfası: http://127.0.0.1:8000/docs
"""
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from engine.analiz import MOTOR_SURUMU, analiz_et
from engine.parser import DILLER

# Tek bir kaynak dosyası için 1 MB fazlasıyla yeterli (Görev 18'de zip için ayrıca ele alınacak).
EN_BUYUK_BOYUT = 1 * 1024 * 1024
IZINLI_UZANTILAR = set(DILLER)  # {".java", ".kt"}

app = FastAPI(
    title="WattSmell API",
    description="Android kodundaki enerji kokularını bulan analiz motorunun web arayüzü.",
    version="0.1.0",
)

# Web arayüzü (Vite) farklı bir portta çalışıyor; tarayıcı bu adreslerden gelen
# isteklere izin versin diye CORS ayarı gerekir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/saglik")
def saglik() -> dict:
    """Sunucu ayakta mı? Yayına alırken (Görev 27) de bu adres kontrol edilir."""
    return {"durum": "ok", "motor_surumu": MOTOR_SURUMU}


@app.post("/api/analizler")
def analiz_baslat(
    dosya: UploadFile = File(..., description="Analiz edilecek .java ya da .kt dosyası"),
) -> dict:
    """Yüklenen dosyayı analiz eder ve sonucu ortak veri biçiminde döndürür.

    Proje adı dosya adından alınır (KonumTakibi.kt -> KonumTakibi). Arayüzde ayrı bir
    proje adı alanı yok; Görev 18'de zip için zip adı, GitHub için depo adı kullanılacak.
    """
    # Yalnızca dosya adını al: "../../etc/passwd" gibi yollar tek bir ada indirgenir.
    ad = Path(dosya.filename or "").name
    uzanti = Path(ad).suffix.lower()
    if uzanti not in IZINLI_UZANTILAR:
        raise HTTPException(400, "Yalnızca .java ve .kt dosyaları kabul edilir.")

    # Sınırdan bir bayt fazla oku: fazlası varsa dosya çok büyük demektir.
    icerik = dosya.file.read(EN_BUYUK_BOYUT + 1)
    if len(icerik) > EN_BUYUK_BOYUT:
        raise HTTPException(413, "Dosya çok büyük (en fazla 1 MB).")
    if not icerik.strip():
        raise HTTPException(400, "Dosya boş.")

    # Geçici klasör "with" bloğu bitince içindekilerle birlikte silinir.
    with tempfile.TemporaryDirectory(prefix="wattsmell_") as klasor:
        yol = Path(klasor) / ad
        yol.write_bytes(icerik)
        return analiz_et(yol, proje=Path(ad).stem)
