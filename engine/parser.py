"""Görev 7: tree-sitter ile Java ve Kotlin dosyalarındaki metot çağrılarını listeler.

Kullanım:
    python parser.py DosyaAdi.java
    python parser.py DosyaAdi.kt
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import tree_sitter_java
import tree_sitter_kotlin
from tree_sitter import Language, Parser

DILLER = {
    ".java": Language(tree_sitter_java.language()),
    ".kt": Language(tree_sitter_kotlin.language()),
}


@dataclass
class Cagri:
    satir: int      # 1'den başlar
    nesne: str      # çağrının yapıldığı nesne, örn. "wakeLock" (yoksa boş)
    metot: str      # örn. "acquire"


def _metin(dugum, kaynak: bytes) -> str:
    return kaynak[dugum.start_byte:dugum.end_byte].decode("utf-8")


def _java_cagri(dugum, kaynak):
    # method_invocation: [object "."] name arguments
    ad = dugum.child_by_field_name("name")
    nesne = dugum.child_by_field_name("object")
    if ad is None:
        return None
    return _metin(nesne, kaynak) if nesne else "", _metin(ad, kaynak)


def _kotlin_cagri(dugum, kaynak):
    # call_expression: ilk çocuk çağrılan ifadedir
    hedef = dugum.children[0]
    if hedef.type == "navigation_expression":
        # a.b.c  -> nesne "a.b", metot "c"
        son = hedef.children[-1]
        ad = son.children[-1] if son.child_count else son
        nesne_dugumu = hedef.children[0]
        return _metin(nesne_dugumu, kaynak), _metin(ad, kaynak)
    if hedef.type in ("simple_identifier", "identifier"):
        return "", _metin(hedef, kaynak)
    return None


def cagrilari_listele(yol: str) -> list[Cagri]:
    uzanti = Path(yol).suffix
    if uzanti not in DILLER:
        raise ValueError(f"Desteklenmeyen dosya türü: {uzanti}")

    kaynak = Path(yol).read_bytes()
    agac = Parser(DILLER[uzanti]).parse(kaynak)
    aranan_tur = "method_invocation" if uzanti == ".java" else "call_expression"
    cozucu = _java_cagri if uzanti == ".java" else _kotlin_cagri

    sonuc = []
    yigin = [agac.root_node]
    while yigin:
        dugum = yigin.pop()
        if dugum.type == aranan_tur:
            bilgi = cozucu(dugum, kaynak)
            if bilgi:
                sonuc.append(Cagri(dugum.start_point[0] + 1, *bilgi))
        yigin.extend(reversed(dugum.children))

    return sorted(sonuc, key=lambda c: c.satir)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    for c in cagrilari_listele(sys.argv[1]):
        hedef = f"{c.nesne}.{c.metot}" if c.nesne else c.metot
        print(f"satır {c.satir:>4}: {hedef}()")
