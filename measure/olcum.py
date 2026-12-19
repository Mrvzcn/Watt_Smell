#!/usr/bin/env python3
"""WattSmell ölçüm betiği (Görev 13: ilk elle ölçüm, sensör uygulaması).

Tek bir ölçüm turu yapar ve sonucu CSV'ye ekler.

Senaryo (sensör için):
  1. Telefon kontrol edilir (bağlı mı, şarjda değil mi, pil %30-80 mi).
  2. Uygulama kapatılır, pil sayaçları sıfırlanır.
  3. Uygulama açılır, "Sensoru baslat" düğmesine dokunulur.
  4. (--senaryo durdur) "Servisi durdur" düğmesine dokunulur.
     Kokulu sürümde servis kapanır ama dinleyici bırakılmaz (sızıntı).
     Temiz sürümde onDestroy() dinleyiciyi bırakır.
  5. Ana ekrana dönülür, ekran kapatılır, --sure saniye beklenir.
  6. Ekran kapalıyken "dumpsys sensorservice" okunur: ivmeölçer hâlâ
     bu uygulamaya açık mı? (Sızıntının doğrudan kanıtı.)
  7. Ekran açılır, batterystats okunur, sonuç CSV'ye yazılır.

Kullanım (Mac'te Terminal):
  python3 olcum.py --cihaz 192.168.1.100:38655 --uygulama sensor --surum smelly --sure 300
  python3 olcum.py --cihaz 192.168.1.100:38655 --uygulama sensor --surum clean  --sure 300

Önce kısa deneme için --sure 60 kullanın.
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

ADB = os.environ.get("ADB") or shutil.which("adb") or os.path.expanduser(
    "~/Library/Android/sdk/platform-tools/adb")

# Her uygulama için: paket kökü, activity, düğmeler.
# Düğme yazıları layout'taki android:text ile birebir aynı olmalı
# (büyük/küçük harf fark etmez).
UYGULAMALAR = {
    "sensor": {
        "paket": "com.wattsmell.sensorsmell",
        "activity": "com.wattsmell.sensorsmell.MainActivity",
        "baslat": "Sensoru baslat",
        "durdur": "Servisi durdur",
    },
}

# Ölçüm CSV sütunları (ekip kararı: D-17 sütunları korundu; planda sütun belirtilmedi).
CSV_BASLIK = ["smell_id", "version", "run", "mah", "energy_mj", "wakelock_s",
              "gps_s", "sensor_s", "battery_level", "timestamp"]
SMELL_ID = {"sensor": "SENSOR_LEAK"}
# CSV'ye girmeyen ek bilgiler ayrı dosyaya yazılır (senaryo, ekran sonrası sensör durumu, model).
EK_BASLIK = ["timestamp", "smell_id", "version", "run", "senaryo", "ekran_kapali_sn",
             "pil_sonu", "sensor_mah", "sensor_acik_mi", "cihaz_modeli", "android"]


# Kablosuz adb ekran uzun süre kapalı kalınca kopabilir. Bu hatalarda bağlantı geri
# gelene kadar (en fazla YENIDEN_DENEME x YENIDEN_BEKLE sn) tekrar denenir.
YENIDEN_DENEME = 20
YENIDEN_BEKLE = 15
KOPMA_IZLERI = ("not found", "offline", "no devices", "device unauthorized", "closed")


def adb(cihaz, *args, kontrol=True):
    for deneme in range(YENIDEN_DENEME + 1):
        sonuc = subprocess.run([ADB, "-s", cihaz, *args], capture_output=True, text=True)
        koptu = sonuc.returncode != 0 and any(i in sonuc.stderr.lower() for i in KOPMA_IZLERI)
        if not koptu or deneme == YENIDEN_DENEME:
            break
        print("   (adb bağlantısı yok, %d sn sonra tekrar denenecek: %d/%d)"
              % (YENIDEN_BEKLE, deneme + 1, YENIDEN_DENEME), flush=True)
        subprocess.run([ADB, "reconnect", "offline"], capture_output=True, text=True)
        subprocess.run([ADB, "devices"], capture_output=True, text=True)
        time.sleep(YENIDEN_BEKLE)
    if kontrol and sonuc.returncode != 0:
        raise RuntimeError("adb hatası: " + " ".join(args) + "\n" + sonuc.stderr.strip())
    return sonuc.stdout


def kabuk(cihaz, komut):
    return adb(cihaz, "shell", komut)


# ---- Ayrıştırıcılar (çıktıdan sayıları çeken, telefonsuz test edilebilen işler) ----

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
    # Eski Android sürümleri "userId=10305", Android 14+ (ör. Samsung A56, Android 17)
    # "appId=10305" yazar; ikisi de kabul edilir.
    m = re.search(r"(?:userId|appId)=(\d+)", paket_cikti)
    return int(m.group(1)) if m else None


def uid_kisa_ad(uid):
    return "u0a%d" % (uid - 10000)


def sure_saniye(parca):
    """'2m 0s 749ms' veya '59s 618ms' gibi bir süreyi saniyeye çevirir."""
    toplam = 0.0
    for sayi, birim in re.findall(r"(\d+)(ms|h|m|s)", parca):
        toplam += {"h": 3600, "m": 60, "s": 1, "ms": 0.001}[birim] * int(sayi)
    return toplam


def _uid_satiri(batterystats, uid_ad):
    """'Estimated power use' bölümündeki 'UID u0a305: 0.257 ( ... )' satırı."""
    for satir in batterystats.splitlines():
        if re.match(r"\s*UID %s:" % re.escape(uid_ad), satir, re.I):
            return satir
    return None


def tahmini_guc_mah(batterystats, uid_ad):
    satir = _uid_satiri(batterystats, uid_ad)
    if satir is None:
        return None
    m = re.search(r"UID %s:\s*([0-9.]+)" % re.escape(uid_ad), satir, re.I)
    return float(m.group(1)) if m else None


def sensor_mah(batterystats, uid_ad):
    """Aynı satırdaki 'sensors=0.012' payı (mAh). Satır var ama pay yoksa 0."""
    satir = _uid_satiri(batterystats, uid_ad)
    if satir is None:
        return None
    m = re.search(r"sensors?=([0-9.]+)", satir)
    return float(m.group(1)) if m else 0.0


def uid_blogu(batterystats, uid_ad):
    """Uygulamanın kendi bölümünün satırları ('u0a305:' başlığından sonrası)."""
    satirlar = batterystats.splitlines()
    for i, satir in enumerate(satirlar):
        if satir.strip() == uid_ad + ":":
            girinti = len(satir) - len(satir.lstrip())
            blok = []
            for sonraki in satirlar[i + 1:]:
                if sonraki.strip() and (len(sonraki) - len(sonraki.lstrip())) <= girinti:
                    break
                blok.append(sonraki)
            return blok
    return None


def sensor_suresi(batterystats, uid_ad):
    """UID bölümündeki 'Sensor 3: 4m 58s 100ms realtime (1 times)' satırlarının toplamı (sn)."""
    blok = uid_blogu(batterystats, uid_ad)
    if blok is None:
        return None
    toplam = 0.0
    for satir in blok:
        m = re.match(r"\s*Sensor\s+\S+:\s*(.+?)\s+realtime", satir)
        if m:
            toplam += sure_saniye(m.group(1))
    return toplam


def sensor_acik_mi(sensorservice, paket):
    """'dumpsys sensorservice' çıktısında paket bir ivmeölçere hâlâ bağlı mı?

    Çıktıda 'Connection Number: N' blokları ve 'Operating Mode' / 'package' satırları
    vardır; biçim sürümlere göre değişir. Bu yüzden paket adının geçtiği satırın
    çevresindeki küçük bir pencerede 'Accel' arıyoruz. Emin olunamazsa elle bakın:
    ham çıktı --ham klasörüne kaydedilir.
    """
    satirlar = sensorservice.splitlines()
    for i, satir in enumerate(satirlar):
        if paket in satir:
            pencere = "\n".join(satirlar[max(0, i - 3):i + 6]).lower()
            if "accel" in pencere:
                return True
    return False


def tr_kucuk(metin):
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


# ---- Telefon işleri ----

def dugmeye_dokun(cihaz, metin):
    kabuk(cihaz, "uiautomator dump /sdcard/wsm_ui.xml")
    ui = kabuk(cihaz, "cat /sdcard/wsm_ui.xml")
    merkez = dugme_merkezi(ui, metin)
    if merkez is None:
        input("'%s' düğmesi bulunamadı. Telefonda ELLE bir kez dokun, sonra Enter'a bas: " % metin)
    else:
        kabuk(cihaz, "input tap %d %d" % merkez)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cihaz", required=True, help="IP:port, örn. 192.168.1.100:38655")
    ap.add_argument("--uygulama", default="sensor", choices=sorted(UYGULAMALAR))
    ap.add_argument("--surum", required=True, choices=["smelly", "clean"])
    ap.add_argument("--senaryo", default="durdur", choices=["durdur", "acik"],
                    help="durdur: servis durdurulur (sızıntı burada görünür). "
                         "acik: servis çalışır bırakılır (kontrol grubu).")
    ap.add_argument("--tekrar", type=int, default=1, help="run numarası (1'den başlar)")
    ap.add_argument("--sure", type=int, default=300, help="ekran kapalı bekleme (saniye)")
    ap.add_argument("--csv", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "sensor_ilk_olcum.csv"))
    ap.add_argument("--ek", default=None, help="ek bilgi CSV yolu (varsayılan: <csv>.ek.csv)")
    ap.add_argument("--ham", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ham"),
                    help="batterystats/sensorservice ham çıktılarının kaydedileceği klasör")
    a = ap.parse_args()

    if not os.path.exists(ADB) and not shutil.which(ADB):
        sys.exit("adb bulunamadı: " + str(ADB) + "  (ADB ortam değişkeniyle yolu verin)")
    cfg = UYGULAMALAR[a.uygulama]
    paket = "%s.%s" % (cfg["paket"], a.surum)
    cihaz = a.cihaz
    subprocess.run([ADB, "connect", cihaz], capture_output=True, text=True)

    pil = kabuk(cihaz, "dumpsys battery")
    baslangic = pil_seviyesi(pil)
    if baslangic is None:
        sys.exit("Pil seviyesi okunamadı. Telefon bağlı mı?")
    if sarjda_mi(pil):
        sys.exit("Telefon şarjda görünüyor. Şarjı çıkar ve tekrar dene.")
    if not 30 <= baslangic <= 80:
        sys.exit("Pil %%%d. Ölçüm için %%30-%%80 arası olmalı." % baslangic)

    uid = uid_bul(kabuk(cihaz, "dumpsys package %s | grep -E 'userId=|appId='" % paket))
    if uid is None:
        sys.exit("Paket bulunamadı: %s (uygulama bu telefona kurulu mu?)" % paket)
    uid_ad = uid_kisa_ad(uid)
    model = kabuk(cihaz, "getprop ro.product.model").strip()
    android = kabuk(cihaz, "getprop ro.build.version.release").strip()
    print("Cihaz hazır: %s (Android %s). Pil %%%d, %s uid %d (%s), senaryo=%s"
          % (model, android, baslangic, paket, uid, uid_ad, a.senaryo))

    try:
        print("1/6 Uygulama kapatılıyor, bildirim izni veriliyor, sayaçlar sıfırlanıyor...")
        kabuk(cihaz, "am force-stop " + paket)
        kabuk(cihaz, "pm grant %s android.permission.POST_NOTIFICATIONS 2>/dev/null; true" % paket)
        kabuk(cihaz, "dumpsys batterystats --reset")
        kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
        kabuk(cihaz, "wm dismiss-keyguard")
        time.sleep(1)

        print("2/6 Uygulama açılıyor...")
        kabuk(cihaz, "am start -n %s/%s" % (paket, cfg["activity"]))
        time.sleep(3)

        print("3/6 '%s' düğmesine dokunuluyor..." % cfg["baslat"])
        dugmeye_dokun(cihaz, cfg["baslat"])
        time.sleep(5)

        if a.senaryo == "durdur":
            print("4/6 '%s' düğmesine dokunuluyor..." % cfg["durdur"])
            dugmeye_dokun(cihaz, cfg["durdur"])
            time.sleep(2)
        else:
            print("4/6 Servis çalışır bırakılıyor (kontrol senaryosu)...")

        print("5/6 Ana ekrana dönülüyor, ekran kapatılıyor, %d sn bekleniyor..." % a.sure)
        kabuk(cihaz, "input keyevent KEYCODE_HOME")
        time.sleep(2)
        t0 = time.time()
        kabuk(cihaz, "input keyevent KEYCODE_SLEEP")
        kalan = a.sure
        while kalan > 0:
            adim = min(30, kalan)
            time.sleep(adim)
            kalan -= adim
            print("   kalan %d sn" % kalan)
        ekran_suresi = int(time.time() - t0)

        # Ekran hâlâ kapalıyken: sensör bu uygulamaya açık mı?
        sensorservice = kabuk(cihaz, "dumpsys sensorservice")

        print("6/6 Ekran açılıyor, sayaçlar okunuyor...")
        kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
        time.sleep(1)
        bitis = pil_seviyesi(kabuk(cihaz, "dumpsys battery"))
        istatistik = kabuk(cihaz, "dumpsys batterystats")
    finally:
        kabuk(cihaz, "am force-stop " + paket)

    mah = tahmini_guc_mah(istatistik, uid_ad)
    s_mah = sensor_mah(istatistik, uid_ad)
    s_sn = sensor_suresi(istatistik, uid_ad)
    acik = sensor_acik_mi(sensorservice, paket)

    zaman = datetime.now().isoformat(timespec="seconds")
    os.makedirs(a.ham, exist_ok=True)
    etiket = "%s_%s_%s_%s" % (a.uygulama, a.surum, a.senaryo, zaman.replace(":", "-"))
    with open(os.path.join(a.ham, etiket + "_batterystats.txt"), "w") as f:
        f.write(istatistik)
    with open(os.path.join(a.ham, etiket + "_sensorservice.txt"), "w") as f:
        f.write(sensorservice)

    print()
    print("=== SONUÇ ===")
    print("Paket                      :", paket)
    print("Senaryo                    :", a.senaryo)
    print("Ekran kapalı süre          :", ekran_suresi, "sn")
    print("Pil                        : %%%s -> %%%s" % (baslangic, bitis))
    print("Tahmini güç (mAh)          :", mah)
    print("  - sensör payı (mAh)      :", s_mah)
    print("Sensör açık kalma (sn)     :", s_sn)
    print("Ekran kapalıyken sensör açık mıydı:", "EVET" if acik else "hayır")
    if mah is None:
        print("UYARI: Tahmini güç okunamadı; ham çıktıya bakın:", a.ham)

    smell = SMELL_ID[a.uygulama]
    tarih = datetime.now().astimezone().isoformat(timespec="seconds")
    yeni = not os.path.exists(a.csv)
    with open(a.csv, "a", newline="") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(CSV_BASLIK)
        # energy_mj, wakelock_s, gps_s bu uygulamada ölçülmüyor: boş (A-08).
        w.writerow([smell, a.surum, a.tekrar, mah, "", "", "", s_sn, baslangic, tarih])
    ek = a.ek or a.csv.replace(".csv", ".ek.csv")
    yeni = not os.path.exists(ek)
    with open(ek, "a", newline="") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(EK_BASLIK)
        w.writerow([tarih, smell, a.surum, a.tekrar, a.senaryo, ekran_suresi, bitis,
                    s_mah, "evet" if acik else "hayir", model, android])
    print("Kaydedildi:", a.csv)


if __name__ == "__main__":
    main()
