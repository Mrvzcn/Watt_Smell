"""PDF raporları: tek analiz ve proje raporu."""
import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from fpdf import FPDF  # noqa: F401  (bağımlılık kurulu mu)

from server.main import app
from server.yetki import gecerli_kullanici
from server_test_yardimci import kullanici_ekle

KOK = Path(__file__).resolve().parents[2]
KOKULU_WL = (KOK / "apps" / "wakelock" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "wakelock"
             / "Senkronizasyon.kt").read_bytes()
KOKULU_KONUM = (KOK / "apps" / "konum" / "app" / "src" / "kokulu" / "java" / "com" / "wattsmell" / "konum"
                / "KonumTakibi.kt").read_bytes()

istemci = TestClient(app)


def analiz(ad: str = "hava-durumu") -> tuple[str, dict]:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("a/Senkronizasyon.kt", KOKULU_WL)
        z.writestr("a/KonumTakibi.kt", KOKULU_KONUM)
    sonuc = istemci.post("/api/analizler", files={"dosya": (f"{ad}.zip", tampon.getvalue())}).json()
    return sonuc["analysis_id"], {u["smell"]: u["id"] for u in sonuc["findings"]}


def _pdf_mi(cevap) -> None:
    assert cevap.status_code == 200
    assert cevap.headers["content-type"] == "application/pdf"
    assert cevap.content.startswith(b"%PDF-")
    assert "attachment" in cevap.headers["content-disposition"]


def test_analiz_raporu_pdf():
    kimlik, u = analiz()
    adres = f"/api/analizler/{kimlik}/uyarilar"
    istemci.post(f"{adres}/{u['wakelock']}/duzeltme")
    istemci.put(f"{adres}/{u['location']}/geri-bildirim", json={"oy": "down", "neden": "bilincli", "aciklama": "Navigasyon"})
    istemci.put(f"/api/analizler/{kimlik}/puan", json={"yildiz": 5, "yorum": "Çok işe yaradı, teşekkürler"})

    cevap = istemci.get(f"/api/analizler/{kimlik}/rapor")
    _pdf_mi(cevap)
    assert f"wattsmell-hava-durumu-{kimlik}.pdf" in cevap.headers["content-disposition"]
    kodsuz = istemci.get(f"/api/analizler/{kimlik}/rapor", params={"kod": "false"})
    _pdf_mi(kodsuz)
    assert len(kodsuz.content) < len(cevap.content)


def test_uyarisiz_analiz_raporu():
    sonuc = istemci.post("/api/analizler", files={"dosya": ("Bos.kt", b"class Bos")}).json()
    _pdf_mi(istemci.get(f"/api/analizler/{sonuc['analysis_id']}/rapor"))


def test_proje_raporu_pdf():
    analiz()
    analiz()
    cevap = istemci.get("/api/projeler/rapor", params={"proje": "hava-durumu"})
    _pdf_mi(cevap)
    assert "wattsmell-hava-durumu-rapor.pdf" in cevap.headers["content-disposition"]
    assert istemci.get("/api/projeler/rapor", params={"proje": "yok"}).status_code == 404


def test_baskasinin_raporu_alinamaz_admin_alabilir():
    kimlik, _ = analiz()
    baska = kullanici_ekle("baska@ornek.com")
    app.dependency_overrides[gecerli_kullanici] = lambda: baska
    assert istemci.get(f"/api/analizler/{kimlik}/rapor").status_code == 404
    assert istemci.get("/api/projeler/rapor", params={"proje": "hava-durumu"}).status_code == 404

    admin = kullanici_ekle("admin@ornek.com", rol="admin")
    app.dependency_overrides[gecerli_kullanici] = lambda: admin
    assert istemci.get(f"/api/analizler/{kimlik}/rapor").status_code == 200
