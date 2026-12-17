"""Görev 20: düzeltme önerileri ve uygula / geri al testleri.

Her düzeltme için asıl soru: "Öneriyi uygularsam koku gerçekten gidiyor mu?"
Bu yüzden her testte:
  1. Düzeltme uygulanır.
  2. Dosya yeniden ayrıştırılır: sözdizimi hatası olmamalı.
  3. Motor yeniden çalıştırılır: aynı kural artık uyarı vermemeli.
  4. Geri alınır: dosya bayt bayt eski hâline dönmeli.

Çalıştırma (depo kökünde):  pytest engine/tests
"""
import shutil
from pathlib import Path

import pytest

from engine.analiz import analiz_et
from engine.duzeltme import DuzeltmeGecmisi, DuzeltmeHatasi, DuzeltmeKomutu
from engine.parser import KodDosyasi

ORNEKLER = Path(__file__).parent / "ornekler"
KOK = Path(__file__).resolve().parents[2]

# Otomatik düzeltme önerilen örnekler (geri kalanlarda after/fix null olmalı)
DUZELTMELI = {
    "K1_HicBirakilmiyor.java", "K3_FinallyYok.java", "K4_FinallyYok.kt", "K5_ZamanAsimliBirakilmiyor.java",
    "KL2_FusedKapatilmiyor.java", "KL5_NavigasyonServisi.kt",
    "KS1_HicKaldirilmiyor.kt", "KS2_AlanDinleyici.java",
}
KOKULU_ORNEKLER = sorted((ORNEKLER).glob("*/kokulu/*"))


def _tek_bulgu(yol: Path) -> dict:
    bulgular = analiz_et(yol)["findings"]
    assert len(bulgular) == 1, bulgular
    return bulgular[0]


def test_hangi_orneklere_duzeltme_oneriliyor():
    olan = {p.name for p in KOKULU_ORNEKLER if _tek_bulgu(p)["fix"] is not None}
    assert olan == DUZELTMELI


@pytest.mark.parametrize("kaynak", [p for p in KOKULU_ORNEKLER if p.name in DUZELTMELI], ids=lambda p: p.name)
def test_uygula_koku_gider_geri_al_eski_hale_doner(kaynak, tmp_path):
    yol = tmp_path / kaynak.name
    shutil.copy(kaynak, yol)
    orijinal = yol.read_bytes()
    bulgu = _tek_bulgu(yol)

    komut = DuzeltmeKomutu.bulgudan(str(yol), bulgu)
    komut.uygula()
    assert yol.read_bytes() != orijinal
    assert not KodDosyasi(str(yol)).agac.root_node.has_error, "düzeltilmiş kodda sözdizimi hatası var"
    kalan = [f for f in analiz_et(yol)["findings"] if f["smell"] == bulgu["smell"]]
    assert kalan == [], "düzeltmeden sonra koku hâlâ var:\n" + yol.read_text(encoding="utf-8")

    komut.geri_al()
    assert yol.read_bytes() == orijinal


@pytest.mark.parametrize("uygulama", ["wakelock", "sensor"])
def test_gercek_uygulamada_duzeltme_kokuyu_giderir(uygulama, tmp_path):
    klasor = KOK / "apps" / uygulama
    if not klasor.exists():
        pytest.skip(f"apps/{uygulama} yok")
    bulgu = analiz_et(klasor)["findings"][0]
    yol = tmp_path / "Kopya.kt"
    shutil.copy(klasor / bulgu["file"], yol)
    orijinal = yol.read_bytes()

    DuzeltmeKomutu.bulgudan(str(yol), bulgu).uygula()
    assert analiz_et(yol)["findings"] == []
    DuzeltmeKomutu.bulgudan(str(yol), bulgu).geri_al()
    assert yol.read_bytes() == orijinal


def test_dosya_degismisse_uygulanmaz(tmp_path):
    yol = tmp_path / "K4_FinallyYok.kt"
    shutil.copy(ORNEKLER / "wakelock" / "kokulu" / yol.name, yol)
    bulgu = _tek_bulgu(yol)
    # Kullanıcı analizden sonra dosyanın başına iki satır eklemiş olsun
    yol.write_text("// yeni satır\n// yeni satır\n" + yol.read_text(encoding="utf-8"), encoding="utf-8")
    once = yol.read_bytes()
    with pytest.raises(DuzeltmeHatasi):
        DuzeltmeKomutu.bulgudan(str(yol), bulgu).uygula()
    assert yol.read_bytes() == once, "hata verdiği hâlde dosyayı değiştirdi"


def test_duzeltmesi_olmayan_bulgudan_komut_olusmaz():
    bulgu = _tek_bulgu(ORNEKLER / "wakelock" / "kokulu" / "K2_AlanHicBirakilmiyor.kt")
    with pytest.raises(DuzeltmeHatasi):
        DuzeltmeKomutu.bulgudan("x.kt", bulgu)


def test_windows_satir_sonlari_korunur(tmp_path):
    yol = tmp_path / "K1_HicBirakilmiyor.java"
    metin = (ORNEKLER / "wakelock" / "kokulu" / yol.name).read_text(encoding="utf-8")
    yol.write_bytes(metin.replace("\n", "\r\n").encode("utf-8"))
    orijinal = yol.read_bytes()
    komut = DuzeltmeKomutu.bulgudan(str(yol), _tek_bulgu(yol))
    komut.uygula()
    assert b"\r\n" in yol.read_bytes() and b"\n" not in yol.read_bytes().replace(b"\r\n", b"")
    komut.geri_al()
    assert yol.read_bytes() == orijinal


def test_gecmis_son_komutu_once_geri_alir(tmp_path):
    adlar = ["K3_FinallyYok.java", "K4_FinallyYok.kt"]
    gecmis, orijinaller = DuzeltmeGecmisi(), {}
    for ad in adlar:
        yol = tmp_path / ad
        shutil.copy(ORNEKLER / "wakelock" / "kokulu" / ad, yol)
        orijinaller[ad] = yol.read_bytes()
        gecmis.uygula(DuzeltmeKomutu.bulgudan(str(yol), _tek_bulgu(yol)))
    assert len(gecmis) == 2

    geri = gecmis.geri_al()
    assert Path(geri.yol).name == adlar[1]
    assert (tmp_path / adlar[1]).read_bytes() == orijinaller[adlar[1]]
    assert (tmp_path / adlar[0]).read_bytes() != orijinaller[adlar[0]]   # ilki hâlâ düzeltilmiş
    gecmis.geri_al()
    assert (tmp_path / adlar[0]).read_bytes() == orijinaller[adlar[0]]
    assert gecmis.geri_al() is None


def test_java_var_olan_karsilik_metoduna_eklenir(tmp_path):
    """onPause zaten var ama içinde kaldırma yok: satır onPause'un başına eklenmeli."""
    yol = tmp_path / "Ekran.java"
    yol.write_text(
        "import android.app.Activity;\n"
        "import android.hardware.*;\n"
        "\n"
        "public class Ekran extends Activity implements SensorEventListener {\n"
        "    private SensorManager sm;\n"
        "    private Sensor ivme;\n"
        "\n"
        "    @Override protected void onResume() {\n"
        "        super.onResume();\n"
        "        sm.registerListener(this, ivme, SensorManager.SENSOR_DELAY_UI);\n"
        "    }\n"
        "\n"
        "    @Override protected void onPause() {\n"
        "        super.onPause();\n"
        "    }\n"
        "\n"
        "    public void onSensorChanged(SensorEvent e) { }\n"
        "    public void onAccuracyChanged(Sensor s, int a) { }\n"
        "}\n", encoding="utf-8")
    bulgu = _tek_bulgu(yol)
    assert bulgu["fix"] == {"start_line": 8, "end_line": 15}
    DuzeltmeKomutu.bulgudan(str(yol), bulgu).uygula()
    satirlar = yol.read_text(encoding="utf-8").split("\n")
    assert satirlar[13] == "        sm.unregisterListener(this);"     # onPause { satırından hemen sonra
    assert not KodDosyasi(str(yol)).agac.root_node.has_error
    assert analiz_et(yol)["findings"] == []
