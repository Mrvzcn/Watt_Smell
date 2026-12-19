#!/usr/bin/env python3
"""WattSmell tekrarlı ölçüm (Görev 22).

Bir uygulamanın iki sürümünü (kokulu/temiz) her biri N kez, KARIŞIK sırayla ölçer.
Her tur olcum_turu.py ile aynıdır (senaryo + EnergyMeter + CSV). Turlar arasında dinlenilir.

Kaldığı yerden devam eder: CSV'de zaten olan turlar sayılır, yalnızca eksikler ölçülür.
Bu yüzden betik yarıda kesilirse (pil bitti, Wi-Fi koptu) aynı komut tekrar çalıştırılır.

Kullanım (depo kökünden):
  python3 measure/tekrarli.py --uygulama wakelock --tekrar 10
  python3 measure/tekrarli.py --uygulama konum    --tekrar 10
  python3 measure/tekrarli.py --uygulama sensor   --tekrar 10     (ivmeölçeri çalışan telefonla)
Deneme için: --tekrar 1 --sure 60 --dinlenme 20 --csv /tmp/deneme.csv
"""
import argparse
import csv
import os
import random
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olcum  # noqa: E402
import olcum_turu  # noqa: E402
import senaryo  # noqa: E402
from enerji_meter import BatteryStatsMeter  # noqa: E402

KOK = os.path.dirname(os.path.abspath(__file__))
EN_FAZLA_HATA = 3


def mevcut_sayilar(csv_yolu, smell):
    """CSV'de her sürüm için kaç tur var."""
    sayilar = {}
    if os.path.exists(csv_yolu):
        with open(csv_yolu, newline="") as f:
            for s in csv.DictReader(f):
                if s.get("smell_id") == smell:
                    sayilar[s["version"]] = sayilar.get(s["version"], 0) + 1
    return sayilar


def plan_olustur(mevcut, surumler, tekrar, tohum):
    """Eksik turların karışık sıralı listesi. Aynı tohum aynı sırayı verir."""
    kalan = []
    for s in surumler:
        kalan += [s] * max(0, tekrar - mevcut.get(s, 0))
    random.Random(tohum).shuffle(kalan)
    return kalan


def on_kontrol(cihaz):
    """Pil %30-80 ve şarjda değil mi? Değilse açıklayıcı hata verir."""
    pil = olcum.kabuk(cihaz, "dumpsys battery")
    seviye = olcum.pil_seviyesi(pil)
    if seviye is None:
        raise RuntimeError("Pil seviyesi okunamadı. Telefon bağlı mı?")
    if olcum.sarjda_mi(pil):
        raise RuntimeError("Telefon şarjda görünüyor.")
    if not 30 <= seviye <= 80:
        raise RuntimeError("Pil %%%d; ölçüm için %%30-%%80 arası olmalı." % seviye)
    return seviye


def uyanik_tut():
    """Mac uyumasın (caffeinate varsa, bu betik bitince kendiliğinden kapanır)."""
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])


def calistir(a):
    cihaz = a.cihaz or olcum_turu.cihaz_bul()
    if not cihaz:
        sys.exit("Bağlı telefon yok. Kablosuz hata ayıklamayı kontrol et (adb devices).")
    if ":" in cihaz:
        subprocess.run([olcum.ADB, "connect", cihaz], capture_output=True, text=True)
    surumler = senaryo.UYGULAMALAR[a.uygulama]["surumler"]
    smell = olcum_turu.SMELL_ID[a.uygulama]
    durdur = olcum_turu.DURDUR_VARSAYILAN[a.uygulama] if a.durdur is None else a.durdur
    senaryo.ELLE_SOR = False   # gözetimsiz çalışırken "elle dokun" diye beklemesin
    meter = BatteryStatsMeter(cihaz)

    plan = plan_olustur(mevcut_sayilar(a.csv, smell), surumler, a.tekrar, a.tohum)
    if not plan:
        print("Hepsi tamam: her sürümde zaten %d tur var (%s)." % (a.tekrar, a.csv))
        return
    toplam = len(plan)
    tur_dk = (a.sure + a.dinlenme + 30) / 60.0
    print("%s: %d tur kaldı, tahmini %.1f saat. Sıra: %s" % (a.uygulama, toplam, toplam * tur_dk / 60, " ".join(plan)))
    uyanik_tut()

    hata = 0
    yapilan = 0
    while plan:
        surum = plan.pop(0)
        try:
            seviye = on_kontrol(cihaz)
            print("\n=== Tur %d/%d: %s (pil %%%d) ===" % (yapilan + 1, toplam, surum, seviye))
            olcum_turu.tur_calistir(meter, cihaz, a.uygulama, surum, a.sure, durdur, a.csv,
                                    ham_klasor=a.ham)
            yapilan += 1
        except RuntimeError as e:
            hata += 1
            print("HATA (%d/%d): %s" % (hata, EN_FAZLA_HATA, e))
            if "Pil" in str(e) or "şarj" in str(e) or "bağlı" in str(e) or hata >= EN_FAZLA_HATA:
                print("Duruyorum. Sorunu düzeltip AYNI komutu tekrar çalıştır; kaldığı yerden devam eder.")
                sys.exit(1)
            plan.append(surum)   # sona ekle, tekrar dene
        if plan:
            print("--- %d sn dinlenme (kalan tur: %d) ---" % (a.dinlenme, len(plan)))
            time.sleep(a.dinlenme)
    print("\nBitti: %d tur yazıldı. Sonuç: %s" % (yapilan, a.csv))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uygulama", required=True, choices=sorted(senaryo.UYGULAMALAR))
    ap.add_argument("--tekrar", type=int, default=10, help="her sürüm için tur sayısı (en az 10, mümkünse 15)")
    ap.add_argument("--sure", type=int, default=300, help="ekran kapalı bekleme (sn)")
    ap.add_argument("--dinlenme", type=int, default=120, help="turlar arası dinlenme (sn)")
    ap.add_argument("--tohum", type=int, default=22, help="karışık sıranın tohumu (aynı tohum = aynı sıra)")
    ap.add_argument("--cihaz", default=None)
    ap.add_argument("--durdur", action=argparse.BooleanOptionalAction, default=None)
    ap.add_argument("--csv", default=None, help="varsayılan: measure/veri/olcum_<uygulama>.csv")
    ap.add_argument("--ham", default=os.path.join(KOK, "ham"))
    a = ap.parse_args()
    if a.csv is None:
        os.makedirs(os.path.join(KOK, "veri"), exist_ok=True)
        a.csv = os.path.join(KOK, "veri", "olcum_%s.csv" % a.uygulama)
    calistir(a)


if __name__ == "__main__":
    main()
