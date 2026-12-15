"""docs/sample-result.json dosyasını ortak veri biçimine göre denetler.

Çalıştırma:  pytest engine/tests/test_schema.py
Gerekenler:  pip install pytest jsonschema

Bu test biçimin kendisini korur. Motor gerçek çıktı üretmeye başlayınca
aynı `check_result` fonksiyonu motorun çıktısını denetlemek için de kullanılabilir.
"""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "docs" / "result.schema.json"
SAMPLE_PATH = ROOT / "docs" / "sample-result.json"


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def schema_errors(result: dict) -> list[str]:
    """JSON Schema'ya uymayan yerleri döndürür."""
    validator = Draft202012Validator(load(SCHEMA_PATH), format_checker=FormatChecker())
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '(kök)'}: {e.message}"
        for e in sorted(validator.iter_errors(result), key=lambda e: list(e.absolute_path))
    ]


def rule_errors(result: dict) -> list[str]:
    """Şemanın ifade edemediği kuralları denetler (bkz. docs/veri-bicimi.md)."""
    errors = []
    ids = [f["id"] for f in result.get("findings", [])]
    if len(ids) != len(set(ids)):
        errors.append("findings: id değerleri benzersiz olmalı")

    for f in result.get("findings", []):
        where = f"findings/{f.get('id', '?')}"
        if f["end_line"] < f["line"]:
            errors.append(f"{where}: end_line, line'dan küçük olamaz")

        fix = f["fix"]
        start, end = (fix["start_line"], fix["end_line"]) if fix else (f["line"], f["end_line"])
        if end < start:
            errors.append(f"{where}: fix.end_line, fix.start_line'dan küçük olamaz")
        if fix and not (start <= f["line"] and f["end_line"] <= end):
            errors.append(f"{where}: bulgu satırları (line–end_line) fix aralığının içinde olmalı")

        before_lines = len(f["before"].split("\n"))
        if before_lines != end - start + 1:
            errors.append(
                f"{where}: before {before_lines} satır, ama değiştirilecek aralık "
                f"{start}–{end} ({end - start + 1} satır)"
            )
    return errors


def check_result(result: dict) -> list[str]:
    return schema_errors(result) + rule_errors(result)


def test_schema_is_valid():
    Draft202012Validator.check_schema(load(SCHEMA_PATH))


def test_sample_matches_format():
    problems = check_result(load(SAMPLE_PATH))
    assert not problems, "Örnek dosya biçime uymuyor:\n" + "\n".join(problems)


def test_sample_covers_all_cases():
    """Örnek dosya, sitenin göstermesi gereken her durumu içermeli."""
    sample = load(SAMPLE_PATH)
    findings = sample["findings"]
    assert {f["smell"] for f in findings} == {"wakelock", "location", "sensor"}
    assert {f["severity"] for f in findings} == {"high", "medium", "low"}
    assert {f["status"] for f in findings} == {"confirmed", "suspicious"}
    assert {f["language"] for f in findings} == {"java", "kotlin"}
    assert any(f["fix"] is None for f in findings), "düzeltmesi olmayan bir bulgu olmalı"
    assert any(f["fix"] is not None for f in findings), "düzeltmesi olan bir bulgu olmalı"
    assert sample["errors"], "en az bir hata kaydı olmalı"


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda r: r["findings"][0].update(smell="WakeLock"), "smell"),
        (lambda r: r["findings"][0].update(line=0), "line"),
        (lambda r: r["findings"][0].update(after=None), "after"),
        (lambda r: r["findings"][0].update(file="C:\\proje\\A.kt"), "file"),
        (lambda r: r["findings"][0].update(file="../../etc/A.kt"), "file"),
        (lambda r: r["findings"][1].update(language="kotlin"), "file"),
        (lambda r: r["findings"][0].update(end_line=41), "end_line"),
        (lambda r: r["findings"][0].pop("status"), "status"),
        (lambda r: r.update(schema_version="2.0"), "schema_version"),
    ],
)
def test_broken_results_are_rejected(change, expected):
    """Biçimi bozan yaygın hataların gerçekten yakalandığını gösterir."""
    result = load(SAMPLE_PATH)
    change(result)
    problems = check_result(result)
    assert problems, "bozuk sonuç kabul edildi"
    assert any(expected in p for p in problems), problems
