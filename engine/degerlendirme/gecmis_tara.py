"""Görev 24: açık kaynak uygulamaların geçmişindeki "kapatma eklendi" commit'lerini tarar.

Her commit için, kapatma satırı (release / unregisterListener / removeUpdates ...)
eklenen her dosyanın commit ÖNCESİ ve SONRASI hâli motordan geçirilir.
  - Öncesinde uyarı var, sonrasında azalmış  -> motor düzeltilen kokuyu yakalamış (aday DOĞRU POZİTİF)
  - Öncesinde açma çağrısı var ama uyarı yok  -> elle bakılacak (aday YANLIŞ NEGATİF)
  - Öncesinde açma çağrısı yok                -> yeni özellik eklenmiş, değerlendirme dışı
Kullanım (depo kökünde): python engine/degerlendirme/gecmis_tara.py <uygulama_klasoru> . > sonuc.json
Ayrıntılar ve sonuçlar: docs/degerlendirme.md
"""
import json
import re
import subprocess
import sys

REPO, MOTOR = sys.argv[1], sys.argv[2]
sys.path.insert(0, MOTOR)
from engine.kurallar import TUM_KURALLAR  # noqa: E402
from engine.parser import KodDosyasi  # noqa: E402

KAPAT = r"(\.release\(|unregisterListener\(|removeUpdates\(|removeLocationUpdates\()"
AC = re.compile(r"(newWakeLock\(|requestLocationUpdates\(|registerListener\()")


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True).stdout


def bulgular(icerik: bytes, yol: str):
    try:
        d = KodDosyasi(yol, kaynak=icerik, goreli_yol=yol)
    except Exception:
        return None
    return [b for k in TUM_KURALLAR for b in k.kontrol_et(d)]


commitler = git("log", "--no-merges", "--format=%H", "-G", KAPAT, "--", "*.java", "*.kt").decode().split()
sonuc = []
for c in commitler:
    dosyalar = git("diff-tree", "--no-commit-id", "-r", "--name-only", "--diff-filter=M", c,
                   "--", "*.java", "*.kt").decode().split()
    for f in dosyalar:
        if "/test/" in f or "androidTest" in f:
            continue
        fark = git("diff", f"{c}^", c, "--", f).decode(errors="replace")
        eklenen = [s for s in fark.splitlines() if s.startswith("+") and re.search(KAPAT, s)]
        if not eklenen:
            continue
        once, sonra = git("show", f"{c}^:{f}"), git("show", f"{c}:{f}")
        if not AC.search(once.decode(errors="replace")):
            continue
        b1, b2 = bulgular(once, f), bulgular(sonra, f)
        if b1 is None or b2 is None:
            continue
        sonuc.append({
            "commit": c[:9],
            "tarih": git("log", "-1", "--format=%cs", c).decode().strip(),
            "mesaj": git("log", "-1", "--format=%s", c).decode().strip()[:90],
            "dosya": f,
            "eklenen": [s[1:].strip()[:100] for s in eklenen][:3],
            "once": [(b.rule_id, b.line, b.severity, b.status) for b in b1],
            "sonra": [(b.rule_id, b.line, b.severity, b.status) for b in b2],
        })
json.dump(sonuc, sys.stdout, ensure_ascii=False, indent=1)
