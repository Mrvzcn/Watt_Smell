"""tree-sitter ile Java ve Kotlin dosyalarını okur (Görev 7, Görev 14'te genişletildi).

Kurallar (engine/kurallar/) dosyayı bu modül üzerinden okur. Burada koku mantığı
yoktur; yalnızca "kodda ne var" sorusunun cevabı vardır.

Komut satırından kullanım (metot çağrılarını listeler):
    python engine/parser.py DosyaAdi.java
    python engine/parser.py DosyaAdi.kt
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import tree_sitter_java
import tree_sitter_kotlin
from tree_sitter import Language, Node, Parser

DILLER = {
    ".java": ("java", Language(tree_sitter_java.language())),
    ".kt": ("kotlin", Language(tree_sitter_kotlin.language())),
}

# Java ve Kotlin aynı şeylere ağaçta farklı adlar verir.
CAGRI_TURLERI = {"method_invocation", "call_expression"}
FINALLY_TURLERI = {"finally_clause", "finally_block"}
FONKSIYON_TURLERI = {
    "method_declaration", "constructor_declaration", "lambda_expression",   # Java
    "function_declaration", "lambda_literal", "anonymous_function",          # Kotlin
    "secondary_constructor", "anonymous_initializer",
}
# Bir çağrının içinde bulunduğu "satır" (ifade) düğümleri
IFADE_TURLERI = {
    "expression_statement", "local_variable_declaration", "return_statement",  # Java
    "property_declaration", "assignment",                                       # Kotlin
}
BLOK_TURLERI = {"block", "statements", "function_body", "class_body", "source_file", "program"}


@dataclass
class Cagri:
    satir: int                      # 1'den başlar
    nesne: str                      # çağrının yapıldığı nesne, örn. "wakeLock" (yoksa boş)
    metot: str                      # örn. "acquire"
    arguman_sayisi: int = 0
    argumanlar: list[str] = field(default_factory=list)   # her argümanın metni
    finally_icinde: bool = False    # çağrı bir finally bloğunun içinde mi?
    dugum: Node | None = field(default=None, repr=False)

    @property
    def degisken(self) -> str:
        """Nesnenin yalın adı: "this.wakeLock" ve "wakeLock?" -> "wakeLock"."""
        adlar = re.findall(r"\w+", self.nesne)
        return adlar[-1] if adlar else ""


@dataclass
class Tanim:
    """Bir değişkenin tanımlandığı yer."""
    ad: str
    alan_mi: bool       # True: sınıf alanı (field/property), False: yerel değişken
    ozel_mi: bool       # private mı?
    satir: int


class KodDosyasi:
    """Bir kaynak dosyası: metni, satırları ve tree-sitter ağacı."""

    def __init__(self, yol: str, kaynak: bytes | None = None, goreli_yol: str | None = None):
        uzanti = Path(yol).suffix
        if uzanti not in DILLER:
            raise ValueError(f"Desteklenmeyen dosya türü: {uzanti}")
        self.yol = yol
        self.goreli_yol = (goreli_yol or Path(yol).name).replace("\\", "/")
        self.dil, dil_kurali = DILLER[uzanti]
        self.kaynak = kaynak if kaynak is not None else Path(yol).read_bytes()
        self.satirlar = self.kaynak.decode("utf-8", errors="replace").replace("\r\n", "\n").split("\n")
        self.agac = Parser(dil_kurali).parse(self.kaynak)

    # --- yardımcılar ---
    def metin(self, dugum: Node) -> str:
        return self.kaynak[dugum.start_byte:dugum.end_byte].decode("utf-8", errors="replace")

    def satir_araligi(self, bas: int, son: int) -> str:
        """1'den başlayan satır numaralarıyla, bas–son arasındaki satırlar."""
        return "\n".join(self.satirlar[bas - 1:son])

    def dugumler(self, turler: set[str]):
        yigin = [self.agac.root_node]
        while yigin:
            d = yigin.pop()
            if d.type in turler:
                yield d
            yigin.extend(reversed(d.children))

    # --- çağrılar ---
    def cagrilar(self) -> list[Cagri]:
        sonuc = []
        for d in self.dugumler(CAGRI_TURLERI):
            bilgi = _java_cagri(d, self) if self.dil == "java" else _kotlin_cagri(d, self)
            if bilgi:
                nesne, metot, argumanlar = bilgi
                sonuc.append(Cagri(
                    satir=d.start_point[0] + 1, nesne=nesne, metot=metot,
                    arguman_sayisi=len(argumanlar), argumanlar=argumanlar,
                    finally_icinde=_ata_var_mi(d, FINALLY_TURLERI),
                    dugum=d,
                ))
        return sorted(sonuc, key=lambda c: c.satir)

    # --- atamalar ve tanımlar ---
    def atanan_degisken(self, cagri: Cagri) -> str | None:
        """`x = a.b()` veya `val x = a.b()` ise "x" döner."""
        d = cagri.dugum.parent
        # Kotlin'de `.apply { }` gibi zincirler araya girebilir; yalnızca doğrudan atamaya bakıyoruz.
        while d is not None and d.type in {"parenthesized_expression", "cast_expression", "as_expression"}:
            d = d.parent
        if d is None:
            return None
        if d.type == "variable_declarator":                       # Java: Tip x = ...
            return self.metin(d.child_by_field_name("name"))
        if d.type == "assignment_expression":                     # Java: x = ... / this.x = ...
            return _son_ad(self.metin(d.child_by_field_name("left")))
        if d.type == "property_declaration":                      # Kotlin: val x = ...
            for c in d.children:
                if c.type == "variable_declaration":
                    return _son_ad(self.metin(c).split(":")[0])
        if d.type == "assignment":                                # Kotlin: x = ...
            return _son_ad(self.metin(d.children[0]))
        return None

    def tanimlar(self, ad: str) -> list[Tanim]:
        sonuc = []
        if self.dil == "java":
            for d in self.dugumler({"field_declaration", "local_variable_declaration"}):
                for c in d.children:
                    if c.type == "variable_declarator" and self.metin(c.child_by_field_name("name")) == ad:
                        alan = d.type == "field_declaration"
                        ozel = any(m.type == "modifiers" and "private" in self.metin(m) for m in d.children)
                        sonuc.append(Tanim(ad, alan, ozel, d.start_point[0] + 1))
        else:
            for d in self.dugumler({"property_declaration"}):
                vd = next((c for c in d.children if c.type == "variable_declaration"), None)
                if vd is None or _son_ad(self.metin(vd).split(":")[0]) != ad:
                    continue
                alan = d.parent is not None and d.parent.type in {"class_body", "source_file"}
                ozel = any(m.type == "modifiers" and "private" in self.metin(m) for m in d.children)
                sonuc.append(Tanim(ad, alan, ozel, d.start_point[0] + 1))
            # class A(private val sm: SensorManager): val/var olan yapıcı parametreleri de alandır
            for d in self.dugumler({"class_parameter"}):
                tur = {c.type for c in d.children}
                kimlik = next((c for c in d.children if c.type in ("identifier", "simple_identifier")), None)
                if kimlik is None or self.metin(kimlik) != ad or not ({"val", "var"} & tur):
                    continue
                ozel = any(m.type == "modifiers" and "private" in self.metin(m) for m in d.children)
                sonuc.append(Tanim(ad, True, ozel, d.start_point[0] + 1))
        return sonuc


# --- ağaçta gezinme yardımcıları ---
def fonksiyonu(dugum: Node) -> Node | None:
    """Düğümü içeren en yakın fonksiyon / lambda."""
    d = dugum.parent
    while d is not None and d.type not in FONKSIYON_TURLERI:
        d = d.parent
    return d


def ifadesi(dugum: Node) -> Node:
    """Çağrıyı içeren tam ifade (satır). Örn. `x.acquire();` ya da `val y = x.f()`."""
    d = dugum
    while d.parent is not None and d.parent.type not in BLOK_TURLERI:
        if d.type in IFADE_TURLERI:
            return d
        d = d.parent
    return d


def _ata_var_mi(dugum: Node, turler: set[str]) -> bool:
    d = dugum.parent
    while d is not None:
        if d.type in turler:
            return True
        d = d.parent
    return False


def _son_ad(metin: str) -> str:
    adlar = re.findall(r"\w+", metin)
    return adlar[-1] if adlar else ""


def _java_cagri(dugum, dosya):
    # method_invocation: [object "."] name arguments
    ad = dugum.child_by_field_name("name")
    nesne = dugum.child_by_field_name("object")
    argumanlar = dugum.child_by_field_name("arguments")
    if ad is None:
        return None
    arg = [dosya.metin(a) for a in argumanlar.named_children if "comment" not in a.type] if argumanlar else []
    return (dosya.metin(nesne) if nesne else ""), dosya.metin(ad), arg


def _kotlin_cagri(dugum, dosya):
    # call_expression: ilk çocuk çağrılan ifade, sonra value_arguments
    hedef = dugum.children[0]
    argumanlar = next((c for c in dugum.children if c.type == "value_arguments"), None)
    arg = [dosya.metin(a) for a in argumanlar.named_children if "comment" not in a.type] if argumanlar else []
    if hedef.type == "navigation_expression":
        # a.b.c  -> nesne "a.b", metot "c"
        son = hedef.children[-1]
        ad = son.children[-1] if son.child_count else son
        return dosya.metin(hedef.children[0]), dosya.metin(ad), arg
    if hedef.type in ("simple_identifier", "identifier"):
        return "", dosya.metin(hedef), arg
    return None


# --- Görev 7'den kalan basit arayüz ---
def cagrilari_listele(yol: str) -> list[Cagri]:
    return KodDosyasi(yol).cagrilar()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    for c in cagrilari_listele(sys.argv[1]):
        hedef = f"{c.nesne}.{c.metot}" if c.nesne else c.metot
        print(f"satır {c.satir:>4}: {hedef}()")
