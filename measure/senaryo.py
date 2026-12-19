#!/usr/bin/env python3
"""WattSmell UI senaryosu (Görev 16): üç örnek uygulamada aynı akış, kendi kendine.

Akış:
  1. Uygulama kapatılır, gerekli izinler verilir (izin penceresi düğmeleri örtmesin).
  2. Uygulama açılır.
  3. "Başlat" düğmesi ekrandan bulunup dokunulur (UI Automator'ın `uiautomator dump`
     çıktısı okunur, düğmenin koordinatı yazısından bulunur).
  4. Ön plan servisinin gerçekten çalıştığı kontrol edilir.
  5. Ana ekrana dönülür, ekran kapatılır, --sure saniye beklenir, ekran açılır.

Bu betik ölçüm YAPMAZ; yalnızca senaryoyu çalıştırır. Ölçüm betiği (Görev 19) bunu
sayaçları sıfırladıktan sonra çağırır.

Kullanım:
  python3 measure/senaryo.py --cihaz IP:PORT --uygulama wakelock --surum kokulu --sure 60
  python3 measure/senaryo.py --cihaz IP:PORT --uygulama konum    --surum temiz  --sure 300
  python3 measure/senaryo.py --cihaz IP:PORT --uygulama sensor   --surum smelly --sure 60
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olcum  # noqa: E402  (adb yardımcıları ve düğme bulucu burada)

# Düğme yazıları, uygulamaların ekranındaki yazıyla birebir aynı olmalı
# (büyük/küçük harf fark etmez).
# Gözetimsiz çalışırken (tekrarli.py) False yapılır: düğme bulunamazsa beklemek yerine hata verir.
ELLE_SOR = True

UYGULAMALAR = {
    "wakelock": {
        "paket": "com.wattsmell.wakelock",
        "surumler": ("kokulu", "temiz"),
        "activity": "com.wattsmell.wakelock.MainActivity",
        "baslat": "Senkronizasyonu başlat",
        "durdur": "Durdur",
        "izinler": ["android.permission.POST_NOTIFICATIONS"],
    },
    "konum": {
        "paket": "com.wattsmell.konum",
        "surumler": ("kokulu", "temiz"),
        "activity": "com.wattsmell.konum.MainActivity",
        "baslat": "Konum takibini başlat",
        "durdur": "Durdur",
        "izinler": [
            "android.permission.ACCESS_FINE_LOCATION",
            "android.permission.ACCESS_COARSE_LOCATION",
            "android.permission.POST_NOTIFICATIONS",
        ],
    },
    "sensor": {
        "paket": "com.wattsmell.sensorsmell",
        "surumler": ("smelly", "clean"),
        "activity": "com.wattsmell.sensorsmell.MainActivity",
        "baslat": "Sensoru baslat",
        "durdur": "Servisi durdur",
        "izinler": ["android.permission.POST_NOTIFICATIONS"],
    },
}


def paket_adi(uygulama, surum):
    cfg = UYGULAMALAR[uygulama]
    if surum not in cfg["surumler"]:
        raise ValueError("%s için sürüm %s olmalı" % (uygulama, " veya ".join(cfg["surumler"])))
    return "%s.%s" % (cfg["paket"], surum)


def on_plan_servis_var(dumpsys_cikti):
    """'dumpsys activity services <paket>' çıktısında ön plan servisi var mı?"""
    return "isForeground=true" in dumpsys_cikti


def dugmeye_dokun(cihaz, metin, deneme=3):
    """Düğmeyi ekrandan bulup dokunur. Bulamazsa elle dokunmayı ister (terminal açıksa)."""
    for _ in range(deneme):
        olcum.kabuk(cihaz, "uiautomator dump /sdcard/wsm_ui.xml")
        ui = olcum.kabuk(cihaz, "cat /sdcard/wsm_ui.xml")
        merkez = olcum.dugme_merkezi(ui, metin)
        if merkez is not None:
            olcum.kabuk(cihaz, "input tap %d %d" % merkez)
            return True
        time.sleep(1)
    if ELLE_SOR and sys.stdin.isatty():
        input("'%s' düğmesi bulunamadı. Telefonda ELLE bir kez dokun, sonra Enter'a bas: " % metin)
        return True
    return False


def senaryo_calistir(cihaz, uygulama, surum, sure, durdur=False, yaz=print):
    """Senaryoyu çalıştırır. Dönen sözlük: servis_calisiyor (bool), ekran_kapali_sn (int)."""
    cfg = UYGULAMALAR[uygulama]
    paket = paket_adi(uygulama, surum)

    yaz("1/5 Uygulama kapatılıyor, izinler veriliyor...")
    olcum.kabuk(cihaz, "am force-stop " + paket)
    for izin in cfg["izinler"]:
        # İzin bu Android sürümünde yoksa pm hata verir; zararsız, devam ederiz.
        olcum.adb(cihaz, "shell", "pm grant %s %s" % (paket, izin), kontrol=False)
    olcum.kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
    olcum.kabuk(cihaz, "wm dismiss-keyguard")
    time.sleep(1)

    yaz("2/5 Uygulama açılıyor...")
    olcum.kabuk(cihaz, "am start -n %s/%s" % (paket, cfg["activity"]))
    time.sleep(3)

    yaz("3/5 '%s' düğmesine dokunuluyor..." % cfg["baslat"])
    if not dugmeye_dokun(cihaz, cfg["baslat"]):
        raise RuntimeError("'%s' düğmesi bulunamadı (uygulama açık mı, ekran kilitli mi?)" % cfg["baslat"])
    time.sleep(5)

    servis = on_plan_servis_var(olcum.kabuk(cihaz, "dumpsys activity services " + paket))
    yaz("4/5 Ön plan servisi: %s" % ("çalışıyor" if servis else "ÇALIŞMIYOR (uyarı)"))
    if durdur:
        yaz("   '%s' düğmesine dokunuluyor (--durdur)..." % cfg["durdur"])
        dugmeye_dokun(cihaz, cfg["durdur"])
        time.sleep(2)

    yaz("5/5 Ana ekrana dönülüyor, ekran kapatılıyor, %d sn bekleniyor..." % sure)
    olcum.kabuk(cihaz, "input keyevent KEYCODE_HOME")
    time.sleep(2)
    t0 = time.time()
    olcum.kabuk(cihaz, "input keyevent KEYCODE_SLEEP")
    kalan = sure
    while kalan > 0:
        adim = min(30, kalan)
        time.sleep(adim)
        kalan -= adim
        yaz("   kalan %d sn" % kalan)
    olcum.kabuk(cihaz, "input keyevent KEYCODE_WAKEUP")
    return {"servis_calisiyor": servis, "ekran_kapali_sn": int(time.time() - t0)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cihaz", required=True, help="IP:port ya da adb seri numarası")
    ap.add_argument("--uygulama", required=True, choices=sorted(UYGULAMALAR))
    ap.add_argument("--surum", required=True)
    ap.add_argument("--sure", type=int, default=300, help="ekran kapalı bekleme (saniye)")
    ap.add_argument("--durdur", action="store_true",
                    help="beklemeden önce 'Durdur' düğmesine de dokun (varsayılan: dokunma)")
    a = ap.parse_args()
    try:
        paket_adi(a.uygulama, a.surum)
    except ValueError as e:
        sys.exit(str(e))
    sonuc = senaryo_calistir(a.cihaz, a.uygulama, a.surum, a.sure, durdur=a.durdur)
    print("Bitti:", sonuc)
    if not sonuc["servis_calisiyor"] and not a.durdur:
        sys.exit("UYARI: ön plan servisi çalışmıyordu; senaryo beklendiği gibi çalışmamış olabilir.")


if __name__ == "__main__":
    main()
