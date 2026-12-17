"""Görev 17: konum ve sensör kurallarının testleri.

Her kokulu örnek tam olarak beklenen bulguyu, her temiz örnek hiç bulgu vermemeli.
Örnekler bütün kurallarla birlikte taranır; böylece bir kural başka bir kokuya ait
dosyada yanlış uyarı veriyorsa test bunu da yakalar.

Çalıştırma (depo kökünde):  pytest engine/tests
"""
from pathlib import Path

import pytest

from engine.analiz import analiz_et
from engine.kurallar import TUM_KURALLAR
from engine.parser import KodDosyasi
from test_schema import check_result

ORNEKLER = Path(__file__).parent / "ornekler"
KOK = Path(__file__).resolve().parents[2]

# (klasör, dosya) -> (rule_id, severity, status, line, end_line)
BEKLENEN = {
    ("konum", "KL1_HicKapatilmiyor.kt"):                ("LocationUpdatesNotRemoved", "high", "confirmed", 13, 14),
    ("konum", "KL2_FusedKapatilmiyor.java"):            ("LocationUpdatesNotRemoved", "high", "confirmed", 16, 16),
    ("konum", "KL3_YanlisDinleyiciKapatiliyor.java"):   ("LocationUpdatesNotRemoved", "high", "confirmed", 13, 13),
    ("konum", "KL4_DinleyiciDisaridan.kt"):             ("LocationUpdatesNotRemoved", "medium", "suspicious", 9, 9),
    ("konum", "KL5_NavigasyonServisi.kt"):              ("LocationUpdatesNotRemoved", "medium", "suspicious", 14, 14),
    ("sensor", "KS1_HicKaldirilmiyor.kt"):              ("SensorListenerNotUnregistered", "high", "confirmed", 15, 15),
    ("sensor", "KS2_AlanDinleyici.java"):               ("SensorListenerNotUnregistered", "high", "confirmed", 17, 18),
    ("sensor", "KS3_YanlisDinleyiciKaldiriliyor.kt"):   ("SensorListenerNotUnregistered", "high", "confirmed", 13, 13),
    ("sensor", "KS4_DinleyiciDisaridan.java"):          ("SensorListenerNotUnregistered", "medium", "suspicious", 11, 11),
    ("sensor", "KS5_AdimSayar.kt"):                     ("SensorListenerNotUnregistered", "medium", "suspicious", 12, 12),
}
KOKU_ADI = {"konum": "location", "sensor": "sensor"}


def tara(yol: Path):
    dosya = KodDosyasi(str(yol))
    return [b for kural in TUM_KURALLAR for b in kural.kontrol_et(dosya)]


@pytest.mark.parametrize("klasor, ad", sorted(BEKLENEN), ids=lambda x: x)
def test_kokulu_ornekte_uyari_var(klasor, ad):
    bulgular = tara(ORNEKLER / klasor / "kokulu" / ad)
    assert len(bulgular) == 1, bulgular
    b = bulgular[0]
    assert (b.rule_id, b.severity, b.status, b.line, b.end_line) == BEKLENEN[(klasor, ad)]
    assert b.smell == KOKU_ADI[klasor]


@pytest.mark.parametrize(
    "yol",
    sorted((ORNEKLER / "konum" / "temiz").iterdir()) + sorted((ORNEKLER / "sensor" / "temiz").iterdir()),
    ids=lambda p: f"{p.parent.parent.name}/{p.name}",
)
def test_temiz_ornekte_uyari_yok(yol):
    assert tara(yol) == []


@pytest.mark.parametrize("klasor", ["konum", "sensor"])
def test_her_kokulu_dosya_beklenende_var(klasor):
    dosyalar = {p.name for p in (ORNEKLER / klasor / "kokulu").iterdir()}
    assert dosyalar == {ad for (k, ad) in BEKLENEN if k == klasor}


def test_tum_ornekler_ortak_bicime_uyar():
    sonuc = analiz_et(ORNEKLER, proje="TumOrnekler")
    assert len(sonuc["findings"]) == 15          # 3 koku x 5 kokulu örnek
    assert sonuc["files_scanned"] == 30          # 3 koku x (5 + 5)
    assert {f["smell"] for f in sonuc["findings"]} == {"wakelock", "location", "sensor"}
    problemler = check_result(sonuc)
    assert not problemler, "\n".join(problemler)


# --- Görev 10, 11, 12'deki gerçek örnek uygulamalar ---
UYGULAMALAR = {
    "wakelock": "app/src/kokulu/java/com/wattsmell/wakelock/Senkronizasyon.kt",
    "konum": "app/src/kokulu/java/com/wattsmell/konum/KonumTakibi.kt",
    "sensor": "app/src/smelly/java/com/wattsmell/sensorsmell/SensorService.kt",
}


@pytest.mark.parametrize("uygulama", sorted(UYGULAMALAR))
def test_gercek_uygulamada_yalniz_kokulu_surum_uyari_verir(uygulama):
    klasor = KOK / "apps" / uygulama
    if not klasor.exists():
        pytest.skip(f"apps/{uygulama} yok")
    sonuc = analiz_et(klasor, proje=uygulama)
    assert [f["file"] for f in sonuc["findings"]] == [UYGULAMALAR[uygulama]]
    assert sonuc["findings"][0]["severity"] == "high"
    assert not check_result(sonuc)
