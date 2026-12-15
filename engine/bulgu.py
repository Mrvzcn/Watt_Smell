"""Bir kuralın bulduğu tek bir sorun.

Alanlar docs/veri-bicimi.md (sürüm 1.0) ile birebir aynıdır. `id` alanını kural değil,
analiz.py verir; çünkü numara bütün analiz boyunca sıralıdır (f1, f2, ...).
"""
from dataclasses import dataclass


@dataclass
class Bulgu:
    smell: str          # wakelock | location | sensor
    rule_id: str        # örn. WakeLockNotReleased
    severity: str       # high | medium | low
    status: str         # confirmed | suspicious
    file: str           # proje köküne göre, "/" ile
    language: str       # java | kotlin
    line: int           # 1'den başlar
    end_line: int
    message: str
    before: str
    after: str | None = None     # Görev 20'de doldurulacak
    fix: dict | None = None      # {"start_line": .., "end_line": ..} — Görev 20

    def sozluk(self, kimlik: str) -> dict:
        """Ortak JSON biçimindeki hali."""
        return {
            "id": kimlik,
            "smell": self.smell,
            "rule_id": self.rule_id,
            "severity": self.severity,
            "status": self.status,
            "file": self.file,
            "language": self.language,
            "line": self.line,
            "end_line": self.end_line,
            "message": self.message,
            "before": self.before,
            "after": self.after,
            "fix": self.fix,
        }
