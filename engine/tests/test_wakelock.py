"""Görev 14: WakeLock kuralının testleri.

Her kokulu örnek tam olarak beklenen bulguyu, her temiz örnek hiç bulgu vermemeli.
Motorun çıktısı ayrıca ortak veri biçimine (docs/result.schema.json) uymalı.

Çalıştırma (depo kökünde):  pytest engine/tests
"""
from pathlib import Path

import pytest

from engine.analiz import analiz_et
from engine.kurallar.wakelock import WakeLockKurali
from engine.parser import KodDosyasi
from test_schema import check_result

ORNEKLER = Path(__file__).parent / "ornekler" / "wakelock"
KOK = Path(__file__).resolve().parents[2]

# dosya adı -> (rule_id, severity, status, line, end_line)
BEKLENEN = {
    "K1_HicBirakilmiyor.java":         ("WakeLockNotReleased",        "high",   "confirmed", 11, 11),
    "K2_AlanHicBirakilmiyor.kt":       ("WakeLockNotReleased",        "high",   "confirmed", 13, 13),
    "K3_FinallyYok.java":              ("WakeLockNotReleasedOnError", "medium", "confirmed", 11, 13),
    "K4_FinallyYok.kt":                ("WakeLockNotReleasedOnError", "medium", "confirmed", 9, 12),
    "K5_ZamanAsimliBirakilmiyor.java": ("WakeLockNotReleased",        "low",    "confirmed", 10, 10),
}


def tara(yol: Path):
    return WakeLockKurali().kontrol_et(KodDosyasi(str(yol)))


@pytest.mark.parametrize("ad", sorted(BEKLENEN))
def test_kokulu_ornekte_uyari_var(ad):
    bulgular = tara(ORNEKLER / "kokulu" / ad)
    assert len(bulgular) == 1, bulgular
    b = bulgular[0]
    assert (b.rule_id, b.severity, b.status, b.line, b.end_line) == BEKLENEN[ad]
    assert b.smell == "wakelock"
    assert "acquire" in b.before


@pytest.mark.parametrize("yol", sorted((ORNEKLER / "temiz").iterdir()), ids=lambda p: p.name)
def test_temiz_ornekte_uyari_yok(yol):
    assert tara(yol) == []


def test_kokulu_klasordeki_her_dosya_beklenende_var():
    assert {p.name for p in (ORNEKLER / "kokulu").iterdir()} == set(BEKLENEN)


def test_cikti_ortak_bicime_uyar():
    sonuc = analiz_et(ORNEKLER, proje="WakeLockOrnekleri")
    assert len(sonuc["findings"]) == 5
    assert sonuc["files_scanned"] == 10
    problemler = check_result(sonuc)
    assert not problemler, "\n".join(problemler)


def test_bos_klasor_gecerli_sonuc_verir(tmp_path):
    sonuc = analiz_et(tmp_path, proje="Bos")
    assert sonuc["findings"] == [] and sonuc["errors"] == []
    assert not check_result(sonuc)


def test_sozdizimi_hatasi_errors_listesine_yazilir(tmp_path):
    (tmp_path / "Bozuk.java").write_text("class Bozuk { void f( { }", encoding="utf-8")
    sonuc = analiz_et(tmp_path, proje="Bozuk")
    assert [e["file"] for e in sonuc["errors"]] == ["Bozuk.java"]
    assert not check_result(sonuc)


@pytest.mark.skipif(not (KOK / "apps" / "wakelock").exists(), reason="örnek uygulama yok")
def test_gercek_ornek_uygulama():
    """Görev 10'daki uygulama: kokulu sürümde 1 uyarı, temiz sürümde hiç yok."""
    sonuc = analiz_et(KOK / "apps" / "wakelock", proje="WakeLock")
    dosyalar = [f["file"] for f in sonuc["findings"]]
    assert dosyalar == ["app/src/kokulu/java/com/wattsmell/wakelock/Senkronizasyon.kt"]
    assert not check_result(sonuc)
