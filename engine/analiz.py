"""Analiz motorunun giriş noktası.

Bir klasördeki (ya da tek bir dosyadaki) bütün .java ve .kt dosyalarını tarar ve
sonucu ortak veri biçiminde (docs/veri-bicimi.md, sürüm 1.0) döndürür.

Komut satırından:
    python -m engine.analiz apps/wakelock
    python -m engine.analiz apps/wakelock --proje WakeLock > sonuc.json
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from engine.kurallar import TUM_KURALLAR
from engine.parser import DILLER, KodDosyasi

MOTOR_SURUMU = "0.1.0"
ATLANAN_KLASORLER = {"build", ".gradle", ".idea", ".git", "node_modules"}


def _dosyalari_bul(kok: Path) -> list[Path]:
    if kok.is_file():
        return [kok] if kok.suffix in DILLER else []
    return sorted(
        p for p in kok.rglob("*")
        if p.is_file() and p.suffix in DILLER
        and not (set(p.relative_to(kok).parts[:-1]) & ATLANAN_KLASORLER)
    )


def analiz_et(yol: str | Path, proje: str | None = None, kurallar=None) -> dict:
    kurallar = TUM_KURALLAR if kurallar is None else kurallar
    kok = Path(yol)
    taban = kok.parent if kok.is_file() else kok
    baslangic = time.monotonic()
    simdi = datetime.now().astimezone()

    bulgular, hatalar = [], []
    dosyalar = _dosyalari_bul(kok)
    for p in dosyalar:
        goreli = p.relative_to(taban).as_posix()
        try:
            dosya = KodDosyasi(str(p), goreli_yol=goreli)
        except (OSError, ValueError) as e:
            hatalar.append({"file": goreli, "message": f"Dosya okunamadı: {e}"})
            continue
        if dosya.agac.root_node.has_error:
            hatalar.append({"file": goreli,
                            "message": "Dosyada sözdizimi hatası var; sonuçlar eksik olabilir."})
        for kural in kurallar:
            bulgular.extend(kural.kontrol_et(dosya))

    bulgular.sort(key=lambda b: (b.file, b.line, b.rule_id))
    return {
        "schema_version": "1.0",
        "analysis_id": "a_" + simdi.strftime("%Y%m%d_%H%M%S"),
        "project": proje or kok.resolve().name or "proje",
        "created_at": simdi.isoformat(timespec="seconds"),
        "engine_version": MOTOR_SURUMU,
        "files_scanned": len(dosyalar),
        "duration_ms": int((time.monotonic() - baslangic) * 1000),
        "findings": [b.sozluk(f"f{i}") for i, b in enumerate(bulgular, start=1)],
        "errors": hatalar,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="WattSmell analiz motoru")
    ap.add_argument("yol", help="Taranacak klasör ya da dosya")
    ap.add_argument("--proje", help="Proje adı (varsayılan: klasör adı)")
    args = ap.parse_args(argv)
    sonuc = analiz_et(args.yol, args.proje)
    json.dump(sonuc, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
