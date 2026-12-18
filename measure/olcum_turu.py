#!/usr/bin/env python3
"""WattSmell tek komutluk ölçüm turu (Görev 19).

Bir komutla: telefonu kontrol et → sayaçları sıfırla → senaryoyu çalıştır
(senaryo.py, Görev 16) → sayaçları oku (EnergyMeter, Adapter) → CSV'ye ekle.
Elle müdahale gerekmez.

Kullanım (depo kökünden):
  python3 measure/olcum_turu.py --uygulama wakelock --surum kokulu --sure 60
  python3 measure/olcum_turu.py --uygulama konum    --surum temiz  --sure 300
  python3 measure/olcum_turu.py --uygulama sensor   --surum smelly --sure 300

--cihaz verilmezse adb'ye bağlı ilk telefon kullanılır. --tekrar verilmezse CSV'deki
aynı (uygulama, sürüm) satırı sayılıp bir sonraki numara kullanılır.
CSV sütunları (D-17): smell_id,version,run,mah,energy_mj,wakelock_s,gps_s,sensor_s,
battery_level,timestamp
"""
import argparse
import csv
import os
import shutil
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olcum  # noqa: E402
import senaryo  # noqa: E402
from enerji_meter import BatteryStatsMeter  # noqa: E402

KOK = os.path.dirname(os.path.abspath(__file__))
CSV_BASLIK = olcum.CSV_BASLIK
SMELL_ID = {"wakelock": "WAKELOCK_LEAK", "konum": "LOCATION_LEAK", "sensor": "SENSOR_LEAK"}
# Sensör uygulamasında iki sürüm de Durdur'a basılmazsa aynı davranır; fark "Servisi
# durdur" sonrasında çıkar. Diğer ikisinde temiz sürüm kendiliğinden bırakır.
DURDUR_VARSAYILAN = {"wakelock": False, "konum": False, "sensor": True}


def sonraki_tekrar(csv_yolu, smell, surum):
    """CSV'de bu (smell, sürüm) için kaç satır varsa bir fazlası."""
    if not os.path.exists(csv_yolu):
        return 1
    with open(csv_yolu, newline="") as f:
        n = sum(1 for s in csv.DictReader(f)
                if s.get("smell_id") == smell and s.get("version") == surum)
    return n + 1


def csv_satiri(smell, surum, tekrar, sonuc, pil, zaman):
    def d(x):
        return "" if x is None else x
    return [smell, surum, tekrar, d(sonuc.mah), d(sonuc.energy_mj), d(sonuc.wakelock_s),
            d(sonuc.gps_s), d(sonuc.sensor_s), d(pil), zaman]


def csv_yaz(csv_yolu, satir):
    yeni = not os.path.exists(csv_yolu)
    with open(csv_yolu, "a", newline="") as f:
        w = csv.writer(f)
        if yeni:
            w.writerow(CSV_BASLIK)
        w.writerow(satir)


def tur_calistir(meter, cihaz, uygulama, surum, sure, durdur, csv_yolu, tekrar=None,
                 ham_klasor=None, senaryo_fn=senaryo.senaryo_calistir, pil_fn=None, temizle_fn=None,
                 yaz=print):
    """Bir ölçüm turu. Enjekte edilebilir parçalar sayesinde telefonsuz test edilebilir."""
    pil_fn = pil_fn or (lambda: olcum.pil_seviyesi(olcum.kabuk(cihaz, "dumpsys battery")))
    paket = senaryo.paket_adi(uygulama, surum)
    temizle_fn = temizle_fn or (lambda: olcum.kabuk(cihaz, "am force-stop " + paket))
    smell = SMELL_ID[uygulama]
    tekrar = tekrar or sonraki_tekrar(csv_yolu, smell, surum)

    baslangic = pil_fn()
    yaz("Ölçüm: %s %s, tekrar %d, pil %%%s" % (uygulama, surum, tekrar, baslangic))
    meter.hazirla(paket)
    try:
        sn = senaryo_fn(cihaz, uygulama, surum, sure, durdur=durdur, yaz=yaz)
        sonuc = meter.oku(paket)
    finally:
        temizle_fn()
    bitis = pil_fn()

    zaman = datetime.now().astimezone().isoformat(timespec="seconds")
    ham = sonuc.ek.pop("ham_batterystats", None)
    if ham is not None and ham_klasor:
        os.makedirs(ham_klasor, exist_ok=True)
        ad = "%s_%s_%d_%s_batterystats.txt" % (uygulama, surum, tekrar, zaman.replace(":", "-"))
        with open(os.path.join(ham_klasor, ad), "w") as f:
            f.write(ham)
    if sonuc.mah is None:
        yaz("UYARI: tahmini güç okunamadı (mAh boş yazılacak); ham çıktıya bakın.")
    if not sn.get("servis_calisiyor") and not durdur:
        yaz("UYARI: ön plan servisi çalışmıyordu; tur geçersiz sayılabilir.")
    csv_yaz(csv_yolu, csv_satiri(smell, surum, tekrar, sonuc, baslangic, zaman))
    yaz("Sonuç: mAh=%s wakelock_s=%s gps_s=%s sensor_s=%s pil %%%s -> %%%s"
        % (sonuc.mah, sonuc.wakelock_s, sonuc.gps_s, sonuc.sensor_s, baslangic, bitis))
    yaz("Kaydedildi: " + csv_yolu)
    return sonuc


def cihaz_bul():
    adb = olcum.ADB
    cikti = subprocess.run([adb, "devices"], capture_output=True, text=True).stdout
    for satir in cikti.splitlines()[1:]:
        parca = satir.split()
        if len(parca) >= 2 and parca[1] == "device":
            return parca[0]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uygulama", required=True, choices=sorted(senaryo.UYGULAMALAR))
    ap.add_argument("--surum", required=True)
    ap.add_argument("--cihaz", default=None, help="IP:port ya da seri no (boşsa ilk bağlı telefon)")
    ap.add_argument("--sure", type=int, default=300, help="ekran kapalı bekleme (saniye)")
    ap.add_argument("--tekrar", type=int, default=None, help="run numarası (boşsa otomatik)")
    ap.add_argument("--durdur", action=argparse.BooleanOptionalAction, default=None,
                    help="'Durdur'a da dokun (varsayılan: yalnızca sensörde evet)")
    ap.add_argument("--csv", default=None,
                    help="varsayılan: measure/olcum_<uygulama>.csv")
    ap.add_argument("--ham", default=os.path.join(KOK, "ham"))
    a = ap.parse_args()

    try:
        senaryo.paket_adi(a.uygulama, a.surum)
    except ValueError as e:
        sys.exit(str(e))
    if not os.path.exists(olcum.ADB) and not shutil.which(olcum.ADB):
        sys.exit("adb bulunamadı: %s (ADB ortam değişkeniyle yolu verin)" % olcum.ADB)
    cihaz = a.cihaz or cihaz_bul()
    if not cihaz:
        sys.exit("Bağlı telefon yok. Kablosuz hata ayıklamayı kontrol et (adb devices).")
    if ":" in cihaz:
        subprocess.run([olcum.ADB, "connect", cihaz], capture_output=True, text=True)

    pil = olcum.kabuk(cihaz, "dumpsys battery")
    seviye = olcum.pil_seviyesi(pil)
    if seviye is None:
        sys.exit("Pil seviyesi okunamadı. Telefon bağlı mı?")
    if olcum.sarjda_mi(pil):
        sys.exit("Telefon şarjda görünüyor. Şarjı çıkar ve tekrar dene.")
    if not 30 <= seviye <= 80:
        sys.exit("Pil %%%d. Ölçüm için %%30-%%80 arası olmalı." % seviye)

    durdur = DURDUR_VARSAYILAN[a.uygulama] if a.durdur is None else a.durdur
    csv_yolu = a.csv or os.path.join(KOK, "olcum_%s.csv" % a.uygulama)
    try:
        tur_calistir(BatteryStatsMeter(cihaz), cihaz, a.uygulama, a.surum, a.sure, durdur,
                     csv_yolu, tekrar=a.tekrar, ham_klasor=a.ham)
    except RuntimeError as e:
        sys.exit("HATA: %s" % e)


if __name__ == "__main__":
    main()
