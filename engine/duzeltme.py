"""Görev 20: düzeltme önerileri ve uygula / geri al (Command kalıbı).

İki kısımdan oluşur:

1. Komut (DuzeltmeKomutu, DuzeltmeGecmisi)
   Bir bulgunun `before`, `after` ve `fix` alanlarından bir komut oluşturur.
   - uygula : dosyada fix.start_line–fix.end_line satırlarını silip yerine `after` koyar.
   - geri_al: eklenen `after` satırlarını silip yerine `before` koyar.
   Kurallar docs/veri-bicimi.md'deki "Düzeltme nasıl uygulanır" bölümüyle aynıdır.
   Dosya bu arada değişmişse (satırlar `before` ile uyuşmuyorsa) komut hiçbir şey
   yapmaz ve hata verir; böylece yanlış yere kod yazılmaz.

2. Üretim yardımcıları
   Kuralların düzeltilmiş kodu üretirken kullandığı ortak araçlar: girinti bulma,
   try/finally ile sarma, yaşam döngüsü metoduna kapatma satırı ekleme.
"""
from dataclasses import dataclass
from pathlib import Path

from tree_sitter import Node

from engine.parser import KodDosyasi

GIRINTI_BIRIMI = "    "


# =====================================================================
# 1. Komut
# =====================================================================
class DuzeltmeHatasi(Exception):
    """Dosya, düzeltmenin beklediği hâlde değil."""


@dataclass
class DuzeltmeKomutu:
    yol: str
    start_line: int
    end_line: int
    before: str
    after: str

    @classmethod
    def bulgudan(cls, yol: str, bulgu: dict) -> "DuzeltmeKomutu":
        if not bulgu.get("fix") or bulgu.get("after") is None:
            raise DuzeltmeHatasi(f"{bulgu.get('id', '?')}: bu bulgu için düzeltme önerisi yok")
        return cls(yol, bulgu["fix"]["start_line"], bulgu["fix"]["end_line"],
                   bulgu["before"], bulgu["after"])

    # --- dosya okuma / yazma (satır sonları korunur: \n ya da \r\n) ---
    def _oku(self) -> tuple[list[str], str, bool]:
        metin = Path(self.yol).read_bytes().decode("utf-8")
        sonu = "\r\n" if "\r\n" in metin else "\n"
        son_satir_bos = metin.endswith(sonu)
        satirlar = metin.split(sonu)
        if son_satir_bos:
            satirlar = satirlar[:-1]
        return satirlar, sonu, son_satir_bos

    def _yaz(self, satirlar: list[str], sonu: str, son_satir_bos: bool) -> None:
        metin = sonu.join(satirlar) + (sonu if son_satir_bos else "")
        Path(self.yol).write_bytes(metin.encode("utf-8"))

    @staticmethod
    def _degistir(satirlar, bas, beklenen: str, yeni: str) -> list[str]:
        """bas (1'den) satırından başlayan `beklenen` metni `yeni` ile değiştirir."""
        eski = beklenen.split("\n")
        son = bas - 1 + len(eski)
        if satirlar[bas - 1:son] != eski:
            raise DuzeltmeHatasi(
                f"satır {bas}–{son} beklenen kodla uyuşmuyor; dosya analizden sonra değişmiş olabilir")
        return satirlar[:bas - 1] + yeni.split("\n") + satirlar[son:]

    def uygula(self) -> None:
        satirlar, sonu, bos = self._oku()
        self._yaz(self._degistir(satirlar, self.start_line, self.before, self.after), sonu, bos)

    def geri_al(self) -> None:
        satirlar, sonu, bos = self._oku()
        self._yaz(self._degistir(satirlar, self.start_line, self.after, self.before), sonu, bos)


class DuzeltmeGecmisi:
    """Uygulanan komutları sırayla tutar; geri_al son komutu geri alır (yığın)."""

    def __init__(self):
        self._yigin: list[DuzeltmeKomutu] = []

    def uygula(self, komut: DuzeltmeKomutu) -> None:
        komut.uygula()
        self._yigin.append(komut)

    def geri_al(self) -> DuzeltmeKomutu | None:
        if not self._yigin:
            return None
        komut = self._yigin.pop()
        komut.geri_al()
        return komut

    def __len__(self):
        return len(self._yigin)


# =====================================================================
# 2. Üretim yardımcıları
# =====================================================================
def girinti(satir: str) -> str:
    return satir[: len(satir) - len(satir.lstrip())]


def _ic_girinti(satirlar: list[str]) -> list[str]:
    return [(GIRINTI_BIRIMI + s) if s.strip() else s for s in satirlar]


def _son_ifade(blok_icindeki: Node) -> Node | None:
    """Bir ifadeyle aynı blokta, ondan sonra gelen son ifade (yorumlar hariç)."""
    son = None
    d = blok_icindeki.next_named_sibling
    while d is not None:
        if "comment" not in d.type:
            son = d
        d = d.next_named_sibling
    return son


def try_finally_ile_sar(dosya: KodDosyasi, acma: Node, birakma_satiri: str,
                        mevcut_birakma: Node | None = None):
    """
    `acma` ifadesinden sonra gelen işi try { } içine alır ve `birakma_satiri`nı finally'ye koyar.
    - mevcut_birakma verilmezse: açmadan sonra bloğun sonuna kadar olan ifadeler sarılır.
    - verilirse: açma ile o bırakma arasındaki ifadeler sarılır, bırakma finally'ye taşınır.
    Döndürür: (start_line, end_line, after) ya da sarılacak iş yoksa None.
    """
    bas = acma.start_point[0] + 1
    acma_son = acma.end_point[0] + 1
    if mevcut_birakma is None:
        son_ifade = _son_ifade(acma)
        if son_ifade is None:
            return None                       # açmadan sonra iş yok: try/finally anlamsız
        son = son_ifade.end_point[0] + 1
        ic = dosya.satirlar[acma_son:son]
    else:
        son = mevcut_birakma.end_point[0] + 1
        ic = dosya.satirlar[acma_son:mevcut_birakma.start_point[0]]
        if not any(s.strip() for s in ic):
            return None

    while ic and not ic[0].strip():          # try { satırından hemen sonra boş satır kalmasın
        ic = ic[1:]
    g = girinti(dosya.satirlar[bas - 1])
    after = (
        dosya.satirlar[bas - 1:acma_son]
        + [f"{g}try {{"]
        + _ic_girinti(ic)
        + [f"{g}}} finally {{", f"{g}{GIRINTI_BIRIMI}{birakma_satiri}", f"{g}}}"]
    )
    return bas, son, "\n".join(after)


# --- yaşam döngüsü ---
KARSILIK = {          # açıldığı metot -> kapatılması gereken metot
    "onResume": "onPause",
    "onStart": "onStop",
    "onCreate": "onDestroy",
    "onStartCommand": "onDestroy",
}


def metot_adi(dosya: KodDosyasi, fn: Node) -> str:
    ad = fn.child_by_field_name("name")
    if ad is None:      # Kotlin
        ad = next((c for c in fn.children if c.type in ("identifier", "simple_identifier")), None)
    return dosya.metin(ad) if ad else ""


def _govde(fn: Node) -> Node | None:
    g = fn.child_by_field_name("body")
    if g is None:
        g = next((c for c in fn.children if c.type in ("function_body", "block")), None)
    if g is not None and g.type == "function_body":
        g = next((c for c in g.children if c.type == "block"), g)
    return g


def yasam_dongusune_ekle(dosya: KodDosyasi, fn: Node, kapat_satiri: str):
    """
    `fn` bir yaşam döngüsü metoduysa (onResume, onStart, onCreate, onStartCommand),
    kapatma satırını karşılık gelen metoda (onPause, onStop, onDestroy) ekler.
    Karşılık metodu yoksa onu `fn`'nin hemen altına oluşturur.
    Döndürür: (start_line, end_line, after) ya da uygun değilse None.
    """
    karsilik = KARSILIK.get(metot_adi(dosya, fn))
    if karsilik is None or fn.parent is None:
        return None
    kotlin = dosya.dil == "kotlin"
    noktali = "" if kotlin else ";"

    kardes = [c for c in fn.parent.named_children if c.type == fn.type]
    hedef = next((c for c in kardes if metot_adi(dosya, c) == karsilik), None)
    g = girinti(dosya.satirlar[fn.start_point[0]])

    if hedef is None:
        bas, son = fn.start_point[0] + 1, fn.end_point[0] + 1
        if kotlin:
            yeni = [f"{g}override fun {karsilik}() {{"]
        else:
            yeni = [f"{g}@Override", f"{g}public void {karsilik}() {{"]
        yeni += [f"{g}{GIRINTI_BIRIMI}{kapat_satiri}{noktali}",
                 f"{g}{GIRINTI_BIRIMI}super.{karsilik}(){noktali}",
                 f"{g}}}"]
        after = dosya.satirlar[bas - 1:son] + [""] + yeni
        return bas, son, "\n".join(after)

    govde = _govde(hedef)
    if govde is None:
        return None
    bas = min(fn.start_point[0], hedef.start_point[0]) + 1
    son = max(fn.end_point[0], hedef.end_point[0]) + 1
    ilk = next((c for c in govde.named_children if "comment" not in c.type), None)
    ic_g = girinti(dosya.satirlar[ilk.start_point[0]]) if ilk else girinti(
        dosya.satirlar[hedef.start_point[0]]) + GIRINTI_BIRIMI
    ekle_sira = govde.start_point[0] + 1          # gövdenin "{" satırından hemen sonra (0'dan)
    satirlar = list(dosya.satirlar[bas - 1:son])
    satirlar.insert(ekle_sira - (bas - 1), f"{ic_g}{kapat_satiri}{noktali}")
    return bas, son, "\n".join(satirlar)
