"""Görev 3: parser.py için deneme testi (CI'ın çalıştığını göstermek için)."""

import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ENGINE))

from parser import cagrilari_listele  # noqa: E402

ORNEKLER = ENGINE / "ornekler"


def test_java_acquire_var_release_yok():
    metotlar = [c.metot for c in cagrilari_listele(str(ORNEKLER / "KilitServisi.java"))]
    assert "acquire" in metotlar
    assert "release" not in metotlar


def test_kotlin_release_var():
    metotlar = [c.metot for c in cagrilari_listele(str(ORNEKLER / "KilitServisi.kt"))]
    assert "release" in metotlar
