#!/usr/bin/env python3
"""WattSmell ölçüm betiği (Görev 13 için ilk sürüm).

Ne yapar?
  1. Telefonu kontrol eder (bağlı mı, pil %30-80 mi, şarjda değil mi).
  2. Uyku modunu (Doze) kapatır, çünkü açıkken Android WakeLock'ları yok sayar.
  3. Uygulamayı kapatır, pil sayaçlarını sıfırlar, uygulamayı açar,
     "Senkronizasyonu başlat" düğmesine BİR KEZ dokunur.
  4. Ekranı kapatır ve --sure saniye bekler.
  5. Ekranı açar, pil sayaçlarını okur, sonucu ekrana ve sonuclar.csv'ye yazar.
  6. Uyku modunu eski haline getirir.

Kullanım (Mac'te Terminal):
  python3 olcum.py --cihaz 192.168.1.100:38655 --paket com.wattsmell.wakelock.kokulu --sure 300

Önce kısa bir deneme için:  --sure 60
"""
import argparse
import csv
import os
import re
import subprocess
import sys
import time
from datetime import datetime

ADB = os.path.expanduser("~/Library/Android/sdk/platform-tools/adb")
ACTIVITY = "com.wattsmell.wakelock.MainActivity"
DUGME_METNI = "Senkronizasyonu başlat"


def adb(cihaz, *args, kontrol=True):
    sonuc = subprocess.run([ADB, "-s", cihaz, *args], capture_output=True, text=True)
    if kontrol and sonuc.returncode != 0:
        raise RuntimeError("adb hatası: " + " ".join(args) + "\n" + sonuc.stderr.strip())
    return sonuc.stdout


def kabuk(cihaz, komut):
    return adb(cihaz, "shell", komut)


# ---- Ayrıştırıcılar (çıktıdan sayıları çeken küçük fonksiyonlar) ----

def pil_seviyesi(metin):
    m = re.search(r"level:\s*(\d+)", metin)
    return int(m.group(1)) if m else None


def sarjda_mi(metin):
    for satir in metin.splitlines():
        s = satir.strip()
        if s.startswith(("AC powered:", "USB powered:", "Wireless powered:")) and s.endswith("true"):
            return True
    return False


def uid_bul(paket_cikti):
    m = re.search(r"userId=(\d+)", paket_cikti)
    return int(m.group(1)) if m else None


def uid_kisa_ad(uid):
    return "u0a%d" % (uid - 10000)


def tahmini_guc_mah(batterystats, uid_ad):
    """'UID u0a305: 0.257 ...' satırındaki toplam tahmini güç (mAh)."""
    m = re.search(r"UID %s:\s*([0-9.]+)" % re.escape(uid_ad), batterystats, re.I)
    return float(m.group(1)) if m else None


def wakelock_mah(batterystats, uid_ad):
    """Aynı satırdaki 'wakelock=0.153' payı (mAh)."""
    for satir in batterystats.splitlines():
        if re.match(r"\s*UID %s:" % re.escape(uid_ad), satir, re.I):
            m = re.search(r"wakelock=([0-9.]+)", satir)
            return float(m.group(1)) if m else 0.0
    return None


def sure_saniye(parca):
    """'2m 0s 749ms' veya '59s 618ms' gibi bir süreyi saniyeye çevirir."""
    toplam = 0.0
    for sayi, birim in re.findall(r"(\d+)(ms|h|m|s)", parca):
        sayi = int(sayi)
        toplam += {"h": 3600, "m": 60, "s": 1, "ms": 0.001}[birim] * sayi
    return toplam


def wakelock_suresi(batterystats, uid_ad):
    """Uygulamanın bölümündeki 'TOTAL wake: ... actual partial' süresi (saniye)."""
    satirlar = batterystats.splitlines()
    for i, satir in enumerate(satirlar):
        if satir.strip() == uid_ad + ":":
            for sonraki in satirlar[i + 1:i + 40]:
                m = re.search(r"TOTAL wake:.*?,\s*(.+?) actual partial", sonraki)
                if m:
                    return sure_saniye(m.group(1))
                m = re.search(r"TOTAL wake:\s*(.+?) blamed partial", sonraki)
                if m and "actual" not in sonraki:
                    return sure_saniye(m.group(1))
    return None


def tr_kucuk(metin):
    """Türkçe'ye uygun küçük harf (İ->i, I->ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def dugme_merkezi(ui_xml, metin):
    """Yazısı 'metin' olan düğmenin ortasını bulur (büyük/küçük harf fark etmez)."""
    hedef = tr_kucuk(metin)
    for m in re.finditer(r"<node[^>]*>", ui_xml):
        dugum = m.group(0)
        t = re.search(r'\btext="([^"]*)"', dugum)
        if t and tr_kucuk(t.group(1)) == hedef:
            b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', dugum)
            if b:
                x1, y1, x2, y2 = map(int, b.groups())
                return (x1 + x2) // 2, (y1 + y2) // 2
    return None


# ---- Ana akış ----

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cihaz", required=True, help="IP:port, örn. 192.168.1.100:38655")
    ap.add_argument("--paket", required=True, help="örn. com.wattsmell.wakelock.kokulu")
    ap.add_argument("--sure", type=int, default=300, help="ekran kapalı bekleme (saniye)")
    a = ap.parse_args()

    if not os.path.exists(ADB):
        sys.exit("adb bulunamadı: " + ADB)
    subprocess.run([ADB, "connect", a.cihaz], capture_output=True, text=True)

    cihaz, paket = a.cihaz, a.paket
    pil = kabuk(cihaz, "dumpsys battery")
    baslangic = pil_seviyesi(pil)
    if baslangic is None:
        sys.exit("Pil seviyesi okunamadı. Telefon bağlı mı?")
    if sarjda_mi(pil):
        sys.exit("Telefon şarjda görünüyor. Şarjı çıkar ve tekrar dene.")
    if not 30 <= baslangic <= 80:
        sys.exit("Pil %%%d. Ölçüm için %%30-%%80 arası olmalı." % baslangic)

    uid = uid_bul(kabuk(cihaz, "dumpsys package %s | grep userId=" % paket))
    if uid is None:
        sys.exit("Paket bulunamadı: " + paket)
    uid_ad = uid_kisa_ad(uid)
    print("Cihaz hazır. Pil %%%d, uid %d (%s)" % (baslangic, uid, uid_ad))

    try:
        print("1/6 Uyku modu (Doze) kapatılıyor...")
        kabuk(cihaz, "dumpsys deviceidle disable")
        print("2/6 Uygulama kapatılıyor, sayaçlar sıfırlanıyor...")
        kabuk(cihaz, "am force-stop " + paket)
        kabuk(cihaz, "dumpsys batterystats --reset")
        kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
        kabuk(cihaz, "wm dismiss-keyguard")
        time.sleep(1)

        print("3/6 Uygulama açılıyor...")
        kabuk(cihaz, "am start -n %s/%s" % (paket, ACTIVITY))
        time.sleep(3)

        print("4/6 '%s' düğmesine dokunuluyor (bir kez)..." % DUGME_METNI)
        kabuk(cihaz, "uiautomator dump /sdcard/wsm_ui.xml")
        ui = kabuk(cihaz, "cat /sdcard/wsm_ui.xml")
        merkez = dugme_merkezi(ui, DUGME_METNI)
        if merkez is None:
            input("Düğme bulunamadı. Telefonda düğmeye ELLE BİR KEZ dokun, sonra Enter'a bas: ")
        else:
            kabuk(cihaz, "input tap %d %d" % merkez)
        time.sleep(2)

        print("5/6 Ekran kapatılıyor, %d saniye bekleniyor..." % a.sure)
        ekran_kapandi = time.time()
        kabuk(cihaz, "input keyevent KEYCODE_SLEEP")
        kalan = a.sure
        while kalan > 0:
            adim = min(30, kalan)
            time.sleep(adim)
            kalan -= adim
            print("   kalan %d sn" % kalan)
        ekran_suresi = int(time.time() - ekran_kapandi)

        print("6/6 Ekran açılıyor, sayaçlar okunuyor...")
        kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
        time.sleep(1)
        bitis = pil_seviyesi(kabuk(cihaz, "dumpsys battery"))
        istatistik = kabuk(cihaz, "dumpsys batterystats")
        mah = tahmini_guc_mah(istatistik, uid_ad)
        kilit = wakelock_suresi(istatistik, uid_ad)
        kilit_mah = wakelock_mah(istatistik, uid_ad)
    finally:
        kabuk(cihaz, "dumpsys deviceidle enable")
        kabuk(cihaz, "am force-stop " + paket)

    print()
    print("=== SONUÇ ===")
    print("Paket               :", paket)
    print("Ekran kapalı süre   :", ekran_suresi, "sn")
    print("Pil                 : %%%s -> %%%s" % (baslangic, bitis))
    print("Tahmini güç (mAh)   :", mah)
    print("  - bunun WakeLock payı (mAh):", kilit_mah)
    print("WakeLock süresi (sn):", kilit)
    print("(Doze ölçüm sırasında kapalıydı, bitince geri açıldı.)")

    dosya = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sonuclar.csv")
    yeni = not os.path.exists(dosya)
    with open(dosya, "a", newline="") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(["zaman", "paket", "ekran_kapali_sn", "pil_basi", "pil_sonu",
                        "tahmini_mah", "wakelock_mah", "wakelock_sn"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), paket, ekran_suresi,
                    baslangic, bitis, mah, kilit_mah, kilit])
    print("Kaydedildi:", dosya)


if __name__ == "__main__":
    main()
