"""WattSmell sunucusu (Görev 9, 18, 21, veritabanı ve giriş).

Web arayüzünden gelen kodu analiz motoruna (engine/) verir ve sonucu ortak veri
biçiminde (docs/veri-bicimi.md, sürüm 1.0) JSON olarak döndürür.

Kaynak üç şekilde gelebilir:
- tek bir .java / .kt dosyası
- Android projesinin .zip dosyası
- herkese açık bir GitHub deposunun adresi

GÜVENLİK: Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz. Motor dosyaları
yalnızca metin olarak okur. Zip'ler server/guvenlik.py ile kontrol edilerek açılır.
Her şey geçici bir klasörde yapılır ve analiz biter bitmez silinir.

Analizler veritabanında saklanır (server/depo.py, server/veritabani.py). Her analiz onu
yapan kullanıcıya aittir; başkası göremez (admin hepsini görebilir). Analiz endpoint'leri
giriş gerektirir: hesap işlemleri server/hesap.py, token kontrolü server/yetki.py içinde.

Çalıştırma (depo kökünden):
    alembic -c server/alembic.ini upgrade head   # tabloları oluşturur / günceller
    uvicorn server.main:app --reload
Deneme sayfası: http://127.0.0.1:8000/docs
"""
import tempfile
import uuid
from pathlib import Path
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine.analiz import MOTOR_SURUMU, analiz_et
from engine.duzeltme import DuzeltmeHatasi, DuzeltmeKomutu
from engine.kurallar import TUM_KURALLAR
from engine.parser import DILLER
from server import admin, geri_bildirim, github, hesap, ozet, rapor
from server.ayarlar import ayarlar
from server.depo import AnalizDeposu, KayitliAnaliz, VeritabaniDeposu
from server.guvenlik import EN_BUYUK_ZIP, GuvenlikHatasi, zip_ac
from server.veritabani import Kullanici, OturumAc, simdi
from server.yetki import gecerli_kullanici

EN_BUYUK_KAYNAK = 1 * 1024 * 1024   # tek .java / .kt dosyası
KAYNAK_UZANTILARI = set(DILLER)     # {".java", ".kt"}
DIL_ADLARI = {".java": "Java", ".kt": "Kotlin"}

app = FastAPI(
    title="WattSmell API",
    description="Android kodundaki enerji kokularını bulan analiz motorunun web arayüzü.",
    version="0.4.0",
)

# Repository kalıbı: sunucunun geri kalanı analizlerin nerede durduğunu bilmez.
depo: AnalizDeposu = VeritabaniDeposu(OturumAc)

app.include_router(hesap.router)
app.include_router(admin.router)

# Web arayüzü (Vite) farklı bir portta çalışıyor; tarayıcı bu adreslerden gelen
# isteklere izin versin diye CORS ayarı gerekir.
app.add_middleware(
    CORSMiddleware,
    allow_origins=ayarlar().cors_listesi,
    allow_methods=["*"],
    allow_headers=["*"],
    # Tarayıcı, indirilen dosyanın adını bu başlıktan okuyabilsin diye.
    expose_headers=["Content-Disposition"],
)


class GithubIstegi(BaseModel):
    url: str
    dal: str = "main"
    kokular: list[str] | None = None   # boşsa hepsi


def _kurallar(kokular: list[str] | None):
    """Kullanıcının seçtiği kokuların kurallarını döndürür (boşsa hepsi)."""
    if not kokular:
        return TUM_KURALLAR
    bilinen = {k.koku for k in TUM_KURALLAR}
    bilinmeyen = set(kokular) - bilinen
    if bilinmeyen:
        raise HTTPException(400, f"Bilinmeyen koku: {', '.join(sorted(bilinmeyen))}")
    return [k for k in TUM_KURALLAR if k.koku in kokular]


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


def _diller(yol: Path) -> list[str]:
    """Taranan kaynak dosyalarının dilleri (Projelerim'deki etiketler için)."""
    dosyalar = [yol] if yol.is_file() else yol.rglob("*")
    return sorted({DIL_ADLARI[d.suffix.lower()] for d in dosyalar if d.suffix.lower() in DIL_ADLARI})


def _analiz_et_ve_kaydet(
    yol: Path, taban: Path, proje: str, kurallar, sahip: Kullanici, kaynak_turu: str, kaynak: str
) -> dict:
    """Motoru çalıştırır, sonuca benzersiz kimlik verir ve depoya kaydeder.

    `taban`: bulgulardaki göreli dosya yollarının başladığı klasör. Geçici klasör
    silinmeden önce uyarı çıkan dosyaların metni okunup saklanır; düzeltilmiş
    dosyayı indirmek için bunlar gerekir.
    """
    sonuc = analiz_et(yol, proje=proje, kurallar=kurallar)
    # Motorun kimliği saniyeye göre; aynı saniyedeki iki analiz çakışmasın.
    sonuc["analysis_id"] = "a_" + uuid.uuid4().hex[:12]
    dosyalar = {}
    for uyari in sonuc["findings"]:
        if uyari["file"] not in dosyalar:
            dosyalar[uyari["file"]] = (taban / uyari["file"]).read_bytes().decode("utf-8", "replace")
    depo.kaydet(KayitliAnaliz(
        sonuc=sonuc, dosyalar=dosyalar, sahip_id=sahip.id,
        kaynak_turu=kaynak_turu, kaynak=kaynak, diller=_diller(yol),
    ))
    return sonuc


def _zipten_analiz(
    zip_yolu: Path, klasor: Path, proje: str, kurallar, sahip: Kullanici, kaynak_turu: str, kaynak: str
) -> dict:
    acilan = klasor / "kaynak"
    acilan.mkdir()
    try:
        sayi = zip_ac(zip_yolu, acilan)
    except GuvenlikHatasi as e:
        raise HTTPException(400, str(e)) from None
    if sayi == 0:
        raise HTTPException(400, "Zip içinde hiç .java ya da .kt dosyası yok.")
    return _analiz_et_ve_kaydet(acilan, acilan, proje, kurallar, sahip, kaynak_turu, kaynak)


@app.post("/api/analizler")
def analiz_baslat(
    dosya: UploadFile = File(..., description="Analiz edilecek .zip, .java ya da .kt dosyası"),
    kokular: list[str] | None = Form(None, description="Aranacak kokular: wakelock, location, sensor (boşsa hepsi)"),
    kullanici: Kullanici = Depends(gecerli_kullanici),
) -> dict:
    """Yüklenen dosyayı analiz eder ve sonucu ortak veri biçiminde döndürür.

    Proje adı dosya adından alınır (KonumTakibi.kt -> KonumTakibi, uygulama.zip -> uygulama).
    """
    # Yalnızca dosya adını al: "../../etc/passwd" gibi yollar tek bir ada indirgenir.
    ad = Path((dosya.filename or "").replace("\\", "/")).name
    uzanti = Path(ad).suffix.lower()
    proje = Path(ad).stem
    kurallar = _kurallar(kokular)

    with tempfile.TemporaryDirectory(prefix="wattsmell_") as gecici:
        klasor = Path(gecici)
        if uzanti == ".zip":
            zip_yolu = klasor / "yuklenen.zip"
            zip_yolu.write_bytes(_oku_sinirli(dosya, EN_BUYUK_ZIP))
            return _zipten_analiz(zip_yolu, klasor, proje, kurallar, kullanici, "yukleme", ad)
        if uzanti in KAYNAK_UZANTILARI:
            yol = klasor / ad
            yol.write_bytes(_oku_sinirli(dosya, EN_BUYUK_KAYNAK))
            return _analiz_et_ve_kaydet(yol, klasor, proje, kurallar, kullanici, "yukleme", ad)
    raise HTTPException(400, "Yalnızca .zip, .java ve .kt dosyaları kabul edilir.")


@app.post("/api/analizler/github")
def github_analiz(istek: GithubIstegi, kullanici: Kullanici = Depends(gecerli_kullanici)) -> dict:
    """Herkese açık bir GitHub deposunu indirir ve analiz eder. Proje adı depo adıdır."""
    try:
        sahip, depo_adi, dal = github.adresi_coz(istek.url, istek.dal)
    except GuvenlikHatasi as e:
        raise HTTPException(400, str(e)) from None
    kurallar = _kurallar(istek.kokular)

    with tempfile.TemporaryDirectory(prefix="wattsmell_") as gecici:
        klasor = Path(gecici)
        zip_yolu = klasor / "depo.zip"
        try:
            github.indir(sahip, depo_adi, dal, zip_yolu)
        except GuvenlikHatasi as e:
            raise HTTPException(400, str(e)) from None
        kaynak = f"github.com/{sahip}/{depo_adi} · {dal}"
        return _zipten_analiz(zip_yolu, klasor, depo_adi, kurallar, kullanici, "github", kaynak)


# ---------------------------------------------------------------------------
# Projelerim, Analiz Geçmişi ve Dashboard (yalnızca giriş yapan kullanıcının verisi)
# ---------------------------------------------------------------------------
@app.get("/api/projeler")
def projeler(kullanici: Kullanici = Depends(gecerli_kullanici)) -> list[ozet.ProjeOzeti]:
    """Kullanıcının projeleri; son analizi en yeni olan başta."""
    with OturumAc() as oturum:
        return ozet.projeler(oturum, kullanici.id)


@app.get("/api/analizler")
def analizler(proje: str | None = None, kullanici: Kullanici = Depends(gecerli_kullanici)) -> list[ozet.AnalizOzeti]:
    """Kullanıcının analizleri, en yeni başta. `proje` verilirse yalnızca o projeninkiler."""
    with OturumAc() as oturum:
        return ozet.analizler(oturum, kullanici.id, proje)


@app.get("/api/pano")
def pano(kullanici: Kullanici = Depends(gecerli_kullanici)) -> ozet.Pano:
    """Dashboard sayıları, koku dağılımı, son analizler ve uyarı doğruluğu.

    Uyarı doğruluğu kullanıcının kendi verisi değil, aracın isabetidir: tüm kullanıcıların oylarından hesaplanır.
    """
    with OturumAc() as oturum:
        return ozet.pano(oturum, kullanici.id, simdi(), geri_bildirim.isabet(oturum))


# ---------------------------------------------------------------------------
# Kayıtlı analizler (Görev 21)
# ---------------------------------------------------------------------------
def _analiz(kimlik: str, kullanici: Kullanici) -> KayitliAnaliz:
    """Analizi getirir. Başkasının analizi de "bulunamadı" der: var olduğu bile belli olmasın."""
    analiz = depo.getir(kimlik)
    if analiz is None or (analiz.sahip_id != kullanici.id and kullanici.rol != "admin"):
        raise HTTPException(404, "Analiz bulunamadı.")
    return analiz


def _kendi_analizi(kimlik: str, kullanici: Kullanici) -> KayitliAnaliz:
    """Değiştiren işlemler (düzeltme, yok sayma, oy, puan) yalnızca analizi yapan kişiye açıktır.

    Admin başkasının analizini görebilir (geri bildirimleri incelemek için) ama değiştiremez.
    """
    analiz = _analiz(kimlik, kullanici)
    if analiz.sahip_id != kullanici.id:
        raise HTTPException(403, "Bu işlemi yalnızca analizi yapan kişi yapabilir.")
    return analiz


def _uyari(analiz: KayitliAnaliz, uyari_id: str) -> dict:
    uyari = analiz.uyari(uyari_id)
    if uyari is None:
        raise HTTPException(404, "Uyarı bulunamadı.")
    return uyari


def _duzeltilmis_metin(analiz: KayitliAnaliz, uyari: dict) -> str:
    """Uyarının düzeltmesini dosyanın tamamına uygular (motordaki Command kalıbıyla)."""
    if not uyari.get("fix") or uyari.get("after") is None:
        raise HTTPException(400, "Bu uyarı için düzeltme önerisi yok.")
    with tempfile.TemporaryDirectory(prefix="wattsmell_") as gecici:
        yol = Path(gecici) / "dosya"
        yol.write_bytes(analiz.dosyalar[uyari["file"]].encode("utf-8"))
        try:
            DuzeltmeKomutu.bulgudan(str(yol), uyari).uygula()
        except DuzeltmeHatasi as e:
            raise HTTPException(409, f"Düzeltme uygulanamadı: {e}") from None
        return yol.read_bytes().decode("utf-8")


@app.get("/api/analizler/son")
def son_analiz(kullanici: Kullanici = Depends(gecerli_kullanici)) -> dict:
    """Kullanıcının en son analizinin kimliği (menüdeki "Analiz Sonuçları" bağlantısı için)."""
    analiz = depo.son(kullanici.id)
    return {"analysis_id": analiz.kimlik if analiz else None}


@app.get("/api/analizler/{kimlik}")
def analiz_getir(kimlik: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> dict:
    return _analiz(kimlik, kullanici).sonuc


@app.post("/api/analizler/{kimlik}/uyarilar/{uyari_id}/duzeltme", status_code=204)
def duzeltme_uygula(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    """Düzeltmeyi uygular. Önce dosyada gerçekten uygulanabildiği denetlenir."""
    analiz = _kendi_analizi(kimlik, kullanici)
    _duzeltilmis_metin(analiz, _uyari(analiz, uyari_id))
    analiz.uygulanan.add(uyari_id)
    depo.guncelle(analiz)
    return Response(status_code=204)


@app.delete("/api/analizler/{kimlik}/uyarilar/{uyari_id}/duzeltme", status_code=204)
def duzeltme_geri_al(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    analiz = _kendi_analizi(kimlik, kullanici)
    _uyari(analiz, uyari_id)
    analiz.uygulanan.discard(uyari_id)
    depo.guncelle(analiz)
    return Response(status_code=204)


@app.get("/api/analizler/{kimlik}/uyarilar/{uyari_id}/duzeltilmis-dosya")
def duzeltilmis_dosya(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    """Düzeltmesi uygulanmış dosyanın tamamını indirir."""
    analiz = _analiz(kimlik, kullanici)
    uyari = _uyari(analiz, uyari_id)
    metin = _duzeltilmis_metin(analiz, uyari)
    ad = Path(uyari["file"]).name
    return Response(
        content=metin.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(ad)}"},
    )


# ---------------------------------------------------------------------------
# PDF raporları
# ---------------------------------------------------------------------------
def _pdf_cevabi(icerik: bytes, ad: str) -> Response:
    return Response(
        content=icerik,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(ad)}"},
    )


def _dosya_adi(proje: str, ek: str) -> str:
    temiz = "".join(c if c.isalnum() or c in "-_" else "-" for c in proje).strip("-") or "proje"
    return f"wattsmell-{temiz}-{ek}.pdf"


@app.get("/api/analizler/{kimlik}/rapor")
def analiz_raporu(kimlik: str, kod: bool = True, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    """Tek analizin PDF raporu. `kod=false` ise önce/sonra kod bölümü eklenmez."""
    analiz = _analiz(kimlik, kullanici)
    with OturumAc() as oturum:
        gb = geri_bildirim.analizin(oturum, kimlik)
    icerik = rapor.analiz_raporu(rapor.RaporGirdisi(kimlik, analiz, gb), kod=kod)
    return _pdf_cevabi(icerik, _dosya_adi(analiz.sonuc.get("project", ""), kimlik))


@app.get("/api/projeler/rapor")
def proje_raporu(proje: str, kod: bool = True, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    """Projenin PDF raporu: tüm sürümlerin tablosu + son analizin ayrıntısı. Proje adıyla seçilir."""
    with OturumAc() as oturum:
        surumler = ozet.analizler(oturum, kullanici.id, proje)
        if not surumler:
            raise HTTPException(404, "Proje bulunamadı.")
        son_id = surumler[0].id
        gb = geri_bildirim.analizin(oturum, son_id)
    son = depo.getir(son_id)
    satirlar = [
        rapor.SurumSatiri(str(a.sira), a.tarih, a.kaynak, a.uyari_sayisi, a.duzeltilen) for a in surumler
    ]
    icerik = rapor.proje_raporu(rapor.RaporGirdisi(son_id, son, gb, satirlar), kod=kod)
    return _pdf_cevabi(icerik, _dosya_adi(proje, "rapor"))


@app.get("/api/analizler/{kimlik}/yok-sayilanlar")
def yok_sayilanlar(kimlik: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> list[str]:
    return sorted(_analiz(kimlik, kullanici).yok_sayilan)


@app.put("/api/analizler/{kimlik}/uyarilar/{uyari_id}/yok-say", status_code=204)
def yok_say(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    analiz = _kendi_analizi(kimlik, kullanici)
    _uyari(analiz, uyari_id)
    analiz.yok_sayilan.add(uyari_id)
    depo.guncelle(analiz)
    return Response(status_code=204)


@app.delete("/api/analizler/{kimlik}/uyarilar/{uyari_id}/yok-say", status_code=204)
def yok_saymayi_kaldir(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    analiz = _kendi_analizi(kimlik, kullanici)
    _uyari(analiz, uyari_id)
    analiz.yok_sayilan.discard(uyari_id)
    depo.guncelle(analiz)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Geri bildirim ("Doğru mu?") ve analiz puanı
# ---------------------------------------------------------------------------
@app.get("/api/analizler/{kimlik}/geri-bildirim")
def geri_bildirim_getir(kimlik: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> geri_bildirim.AnalizGeriBildirimi:
    """Analizdeki oylar ve verilen puan (sayfa yenilenince geri yüklemek için)."""
    _analiz(kimlik, kullanici)
    with OturumAc() as oturum:
        return geri_bildirim.analizin(oturum, kimlik)


@app.put("/api/analizler/{kimlik}/uyarilar/{uyari_id}/geri-bildirim", status_code=204)
def oy_ver(
    kimlik: str, uyari_id: str, istek: geri_bildirim.OyIstegi, kullanici: Kullanici = Depends(gecerli_kullanici)
) -> Response:
    """Uyarı doğru mu? `{"oy": "up"}` doğru, `{"oy": "down"}` yanlış alarm.

    Yanlış alarmda isteğe bağlı neden (baska_yerde, bilincli, yanlis_okuma, diger) ve açıklama (en fazla 500 karakter).
    """
    uyari = _uyari(_kendi_analizi(kimlik, kullanici), uyari_id)
    with OturumAc() as oturum:
        geri_bildirim.oy_ver(oturum, kimlik, uyari, kullanici.id, istek)
    return Response(status_code=204)


@app.delete("/api/analizler/{kimlik}/uyarilar/{uyari_id}/geri-bildirim", status_code=204)
def oyu_geri_al(kimlik: str, uyari_id: str, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    uyari = _uyari(_kendi_analizi(kimlik, kullanici), uyari_id)
    with OturumAc() as oturum:
        geri_bildirim.oy_ver(oturum, kimlik, uyari, kullanici.id, None)
    return Response(status_code=204)


@app.put("/api/analizler/{kimlik}/puan", status_code=204)
def puan_ver(kimlik: str, istek: geri_bildirim.PuanIstegi, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Response:
    """Analizi değerlendir: 1–5 yıldız ve isteğe bağlı yorum (en fazla 1000 karakter). Tekrar verilirse güncellenir."""
    _kendi_analizi(kimlik, kullanici)
    with OturumAc() as oturum:
        geri_bildirim.puan_ver(oturum, kimlik, kullanici.id, istek)
    return Response(status_code=204)
