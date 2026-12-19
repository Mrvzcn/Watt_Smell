"""PDF raporları: tek analiz raporu ve proje raporu (tüm sürümler + son analizin ayrıntısı).

fpdf2 ile sunucuda üretilir. Türkçe harfler (ğ, ş, ı, İ...) için `fontlar/` içindeki DejaVu
fontları kullanılır (lisansı: fontlar/LICENSE-DejaVu.txt). Rapor yalnızca analiz sonucunu
okur; yüklenen kod çalıştırılmaz.
"""
import textwrap
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from server.depo import KayitliAnaliz
from server.geri_bildirim import AnalizGeriBildirimi

FONTLAR = Path(__file__).resolve().parent / "fontlar"
TR = timezone(timedelta(hours=3))     # Türkiye 2016'dan beri yaz/kış saati uygulamıyor

KOKU = {"wakelock": "WakeLock", "location": "Konum", "sensor": "Sensör"}
ONEM = {"high": "Yüksek", "medium": "Orta", "low": "Düşük"}
NEDEN = {
    "baska_yerde": "Kaynak başka bir yerde kapatılıyor",
    "bilincli": "Bilinçli kullanım",
    "yanlis_okuma": "Kod yanlış okunmuş",
    "diger": "Diğer",
}

YESIL = (15, 122, 74)
KOYU = (15, 26, 20)
GRI = (91, 102, 96)
CIZGI = (226, 231, 228)
ACIK = (245, 247, 246)


@dataclass
class SurumSatiri:
    """Proje raporundaki sürüm tablosunun bir satırı (server/ozet.py: AnalizOzeti'nden)."""
    surum: str
    tarih: datetime
    kaynak: str
    uyari_sayisi: int
    duzeltilen: int


@dataclass
class RaporGirdisi:
    analiz_id: str
    analiz: KayitliAnaliz
    geri_bildirim: AnalizGeriBildirimi
    surumler: list[SurumSatiri] = field(default_factory=list)   # yalnızca proje raporunda


def tarih_metni(t: datetime | str) -> str:
    if isinstance(t, str):
        t = datetime.fromisoformat(t)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t.astimezone(TR).strftime("%d.%m.%Y %H:%M")


class _Pdf(FPDF):
    def __init__(self, baslik: str):
        super().__init__(format="A4")
        self.baslik = baslik
        self.add_font("dejavu", "", str(FONTLAR / "DejaVuSans.ttf"))
        self.add_font("dejavu", "B", str(FONTLAR / "DejaVuSans-Bold.ttf"))
        self.add_font("mono", "", str(FONTLAR / "DejaVuSansMono.ttf"))
        self.set_auto_page_break(True, margin=18)
        self.set_margins(16, 16, 16)
        self.set_title(baslik)
        self.set_creator("WattSmell")

    def header(self):
        self.set_font("dejavu", "B", 9)
        self.set_text_color(*YESIL)
        self.cell(0, 6, "WattSmell", new_x=XPos.LMARGIN, new_y=YPos.TOP)
        self.set_font("dejavu", "", 8)
        self.set_text_color(*GRI)
        self.cell(0, 6, self.baslik, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(*CIZGI)
        self.line(self.l_margin, self.get_y() + 1, self.w - self.r_margin, self.get_y() + 1)
        self.ln(5)

    def footer(self):
        self.set_y(-12)
        self.set_font("dejavu", "", 8)
        self.set_text_color(*GRI)
        self.cell(0, 6, f"Sayfa {self.page_no()} / {{nb}}", align="C")

    # --- yardımcılar -------------------------------------------------------
    def bolum(self, metin: str):
        self.ln(3)
        self.set_font("dejavu", "B", 12)
        self.set_text_color(*KOYU)
        self.cell(0, 8, metin, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def paragraf(self, metin: str, boyut: float = 9.5, renk=GRI):
        self.set_font("dejavu", "", boyut)
        self.set_text_color(*renk)
        self.multi_cell(0, 5, metin, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def bilgi_satirlari(self, satirlar: list[tuple[str, str]]):
        for etiket, deger in satirlar:
            self.set_font("dejavu", "", 9.5)
            self.set_text_color(*GRI)
            self.cell(38, 6, etiket, new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.set_text_color(*KOYU)
            self.multi_cell(0, 6, deger, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def sayi_kutulari(self, kutular: list[tuple[str, str]]):
        genislik = (self.w - self.l_margin - self.r_margin - 4 * (len(kutular) - 1)) / len(kutular)
        y = self.get_y()
        for i, (etiket, deger) in enumerate(kutular):
            x = self.l_margin + i * (genislik + 4)
            self.set_fill_color(*ACIK)
            self.rect(x, y, genislik, 18, style="F")
            self.set_xy(x + 3, y + 2.5)
            self.set_font("dejavu", "", 8)
            self.set_text_color(*GRI)
            self.cell(genislik - 6, 4, etiket)
            self.set_xy(x + 3, y + 8)
            self.set_font("dejavu", "B", 14)
            self.set_text_color(*KOYU)
            self.cell(genislik - 6, 7, deger)
        self.set_xy(self.l_margin, y + 22)

    def tablo(self, basliklar: list[str], satirlar: list[list[str]], genislikler: tuple[int, ...]):
        self.set_font("dejavu", "", 8.5)
        self.set_text_color(*KOYU)
        self.set_draw_color(*CIZGI)
        with self.table(
            col_widths=genislikler, line_height=5, text_align="LEFT", borders_layout="HORIZONTAL_LINES",
            headings_style=_baslik_stili(), first_row_as_headings=True,
        ) as t:
            t.row(basliklar)
            for s in satirlar:
                t.row(s)
        self.ln(2)

    def kod(self, etiket: str, metin: str):
        self.set_font("dejavu", "B", 8.5)
        self.set_text_color(*GRI)
        self.cell(0, 5, etiket, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_font("mono", "", 7.5)
        self.set_text_color(*KOYU)
        self.set_fill_color(*ACIK)
        self.multi_cell(0, 4, textwrap.dedent(metin.expandtabs(4)).strip("\n").rstrip() or " ", fill=True, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(1.5)


def _baslik_stili():
    from fpdf.fonts import FontFace
    return FontFace(family="dejavu", emphasis="BOLD", color=GRI, fill_color=ACIK)


# --- içerik ------------------------------------------------------------------
def _uyari_durumu(analiz: KayitliAnaliz, uyari_id: str) -> str:
    if uyari_id in analiz.uygulanan:
        return "Düzeltildi"
    if uyari_id in analiz.yok_sayilan:
        return "Yok sayıldı"
    return "Açık"


def _oy_metni(g: AnalizGeriBildirimi, uyari_id: str) -> str:
    oy = g.oylar.get(uyari_id)
    if oy == "up":
        return "Doğru"
    if oy == "down":
        detay = g.nedenler.get(uyari_id)
        return f"Yanlış ({NEDEN[detay.neden]})" if detay and detay.neden else "Yanlış"
    return "-"


def _analiz_bolumu(pdf: _Pdf, girdi: RaporGirdisi, kod: bool, baslik: str):
    a, s, g = girdi.analiz, girdi.analiz.sonuc, girdi.geri_bildirim
    uyarilar = s.get("findings", [])
    pdf.bolum(baslik)
    pdf.bilgi_satirlari([
        ("Proje", s.get("project", "")),
        ("Tarih", tarih_metni(s["created_at"])),
        ("Kaynak", a.kaynak or ("GitHub" if a.kaynak_turu == "github" else "Yükleme")),
        ("Taranan dosya", f"{s.get('files_scanned', 0)} ({', '.join(a.diller) or '-'})"),
        ("Motor sürümü", s.get("engine_version", "")),
        ("Analiz kimliği", girdi.analiz_id),
    ])
    pdf.ln(2)
    pdf.sayi_kutulari([
        ("Uyarı", str(len(uyarilar))),
        ("Düzeltilen", str(sum(1 for u in uyarilar if u["id"] in a.uygulanan))),
        ("Yok sayılan", str(sum(1 for u in uyarilar if u["id"] in a.yok_sayilan))),
        ("Değerlendirme", f"{g.puan.yildiz} / 5" if g.puan else "-"),
    ])

    dagilim = [(KOKU.get(k, k), sum(1 for u in uyarilar if u["smell"] == k)) for k in KOKU]
    pdf.paragraf("Koku dağılımı: " + " · ".join(f"{ad} {n}" for ad, n in dagilim), renk=KOYU)

    if not uyarilar:
        pdf.ln(2)
        pdf.paragraf("Bu analizde enerji kokusu bulunmadı.")
    else:
        pdf.bolum("Uyarılar")
        satirlar = [
            [
                KOKU.get(u["smell"], u["smell"]), ONEM.get(u.get("severity", ""), "-"),
                f"{Path(u['file']).name}:{u['line']}", u["message"],
                _uyari_durumu(a, u["id"]), _oy_metni(g, u["id"]),
            ]
            for u in uyarilar
        ]
        pdf.tablo(["Koku", "Önem", "Dosya", "Açıklama", "Durum", "Geri bildirim"], satirlar, (18, 14, 32, 66, 20, 28))

    hatalar = s.get("errors", [])
    if hatalar:
        pdf.bolum("Okunamayan dosyalar")
        for h in hatalar:
            pdf.paragraf(f"{h['file']}: {h['message']}")

    if g.puan and g.puan.yorum:
        pdf.bolum("Geliştiricinin yorumu")
        pdf.paragraf(f"“{g.puan.yorum}”", renk=KOYU)

    if kod:
        duzeltilebilir = [u for u in uyarilar if u.get("after") is not None]
        if duzeltilebilir:
            pdf.bolum("Önce / sonra kod")
            for u in duzeltilebilir:
                pdf.set_font("dejavu", "B", 9.5)
                pdf.set_text_color(*KOYU)
                pdf.multi_cell(
                    0, 5, f"{KOKU.get(u['smell'], u['smell'])} · {u['file']}:{u['line']} · {_uyari_durumu(a, u['id'])}",
                    new_x=XPos.LMARGIN, new_y=YPos.NEXT,
                )
                pdf.kod("Önce", u.get("before", ""))
                pdf.kod("Sonra", u["after"])

    pdf.ln(3)
    pdf.paragraf(
        "Not: Kod, türleri çözülmeden yapısal olarak okunur (tree-sitter). Kaynak başka bir dosyada "
        "kapatılıyorsa uyarı yanlış olabilir. Enerji ölçüm sonuçları Enerji Ölçümleri sayfasındadır.",
        boyut=8,
    )


def analiz_raporu(girdi: RaporGirdisi, kod: bool = True) -> bytes:
    proje = girdi.analiz.sonuc.get("project", "")
    pdf = _Pdf(f"Analiz raporu · {proje}")
    pdf.add_page()
    _kapak(pdf, "Analiz Raporu", proje)
    _analiz_bolumu(pdf, girdi, kod, "Analiz bilgileri")
    return bytes(pdf.output())


def proje_raporu(girdi: RaporGirdisi, kod: bool = True) -> bytes:
    proje = girdi.analiz.sonuc.get("project", "")
    pdf = _Pdf(f"Proje raporu · {proje}")
    pdf.add_page()
    _kapak(pdf, "Proje Raporu", proje)

    pdf.bolum("Sürümler")
    pdf.paragraf(f"{len(girdi.surumler)} analiz. Uyarı sayısının sürümler boyunca değişimi:")
    pdf.ln(1)
    pdf.tablo(
        ["Sürüm", "Tarih", "Kaynak", "Uyarı", "Düzeltilen"],
        [[s.surum, tarih_metni(s.tarih), s.kaynak or "-", str(s.uyari_sayisi), str(s.duzeltilen)] for s in girdi.surumler],
        (20, 36, 72, 25, 25),
    )
    _analiz_bolumu(pdf, girdi, kod, f"Son analiz ({girdi.surumler[0].surum}. sürüm)" if girdi.surumler else "Son analiz")
    return bytes(pdf.output())


def _kapak(pdf: _Pdf, tur: str, proje: str):
    pdf.set_font("dejavu", "B", 20)
    pdf.set_text_color(*KOYU)
    pdf.cell(0, 10, f"{proje} · {tur}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "", 9)
    pdf.set_text_color(*GRI)
    pdf.cell(0, 6, f"Oluşturulma: {tarih_metni(datetime.now(timezone.utc))}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
