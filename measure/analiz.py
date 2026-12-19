#!/usr/bin/env python3
"""WattSmell ölçüm analizi (Görev 25): medyan, Mann-Whitney U testi, kutu grafiği.

Girdi : measure/veri/olcum_*.csv (Görev 22'nin ham verisi; sütunlar D-17)
Çıktı : measure/sonuc/
          ozet.csv      sonuç tablosu (insan okusun)
          ozet.json     sitenin okuduğu biçim (web/src/domain/types.ts: MeasurementResult[])
          kutu_<koku>.png ve kutu_hepsi.png   kutu grafikleri

Karşılaştırılan ölçü: uygulamanın tahmini güç tüketimi (mAh, batterystats). Kokulu sürüm
(kokulu / smelly) ile temiz sürüm (temiz / clean) karşılaştırılır. Test: iki yönlü
Mann-Whitney U (dağılım varsayımı yok, az tekrarda uygun). p < 0.05 anlamlı sayılır.

Kullanım (depo kökünden):
  python3 measure/analiz.py
  python3 measure/analiz.py --veri measure/veri --cikti measure/sonuc
"""
import argparse
import csv
import glob
import json
import os
import sys

import numpy as np

SMELL_KOKU = {"WAKELOCK_LEAK": "wakelock", "LOCATION_LEAK": "location", "SENSOR_LEAK": "sensor"}
KOKULU = {"kokulu", "smelly"}
TEMIZ = {"temiz", "clean"}
ETIKET = {"wakelock": "WakeLock", "location": "Konum", "sensor": "Sensör"}
KOK = os.path.dirname(os.path.abspath(__file__))


def csv_oku(yollar):
    """Satırları {koku: {'smelly': [mAh...], 'clean': [mAh...]}} olarak toplar."""
    veri, atlanan = {}, 0
    for yol in yollar:
        with open(yol, newline="") as f:
            for s in csv.DictReader(f):
                koku = SMELL_KOKU.get(s.get("smell_id"))
                grup = "smelly" if s.get("version") in KOKULU else "clean" if s.get("version") in TEMIZ else None
                try:
                    mah = float(s.get("mah", ""))
                except ValueError:
                    mah = None
                if koku is None or grup is None or mah is None:
                    atlanan += 1
                    continue
                veri.setdefault(koku, {"smelly": [], "clean": []})[grup].append(mah)
    return veri, atlanan


def bes_sayi(x):
    """[min, Q1, medyan, Q3, max] (sitenin FiveNumber biçimi)."""
    q = np.percentile(x, [0, 25, 50, 75, 100])
    return [round(float(v), 4) for v in q]


def karsilastir(smelly, clean):
    """İki grubu karşılaştırır. Mann-Whitney U (iki yönlü)."""
    from scipy.stats import mannwhitneyu
    u, p = mannwhitneyu(smelly, clean, alternative="two-sided")
    med_s, med_c = float(np.median(smelly)), float(np.median(clean))
    return {
        "smelly": bes_sayi(smelly), "clean": bes_sayi(clean),
        "pValue": float(p), "u": float(u),
        "runsSmelly": len(smelly), "runsClean": len(clean),
        "medyan_fark_yuzde": (100.0 * (med_s - med_c) / med_s) if med_s else None,
    }


def analiz_et(veri, en_az=2):
    """Her koku için sonuç sözlüğü. Yeterli tur yoksa koku atlanır (uyarı listesiyle)."""
    sonuclar, uyarilar = [], []
    for koku in ("wakelock", "location", "sensor"):
        g = veri.get(koku)
        if not g:
            uyarilar.append("%s: veri yok" % ETIKET[koku])
            continue
        if len(g["smelly"]) < en_az or len(g["clean"]) < en_az:
            uyarilar.append("%s: yetersiz tur (kokulu %d, temiz %d; en az %d gerekli)"
                            % (ETIKET[koku], len(g["smelly"]), len(g["clean"]), en_az))
            continue
        r = karsilastir(g["smelly"], g["clean"])
        r["smell"] = koku
        sonuclar.append(r)
        if min(len(g["smelly"]), len(g["clean"])) < 10:
            uyarilar.append("%s: tur sayısı 10'dan az (kokulu %d, temiz %d)"
                            % (ETIKET[koku], len(g["smelly"]), len(g["clean"])))
    return sonuclar, uyarilar


def site_json(sonuclar):
    """web/src/domain/types.ts içindeki MeasurementResult[] biçimi (yalnızca o alanlar)."""
    return [{"smell": r["smell"], "smelly": r["smelly"], "clean": r["clean"],
             "pValue": round(r["pValue"], 6), "runsSmelly": r["runsSmelly"], "runsClean": r["runsClean"]}
            for r in sonuclar]


def tablo_yaz(sonuclar, yol):
    with open(yol, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["koku", "kokulu_tur", "temiz_tur", "kokulu_medyan_mah", "temiz_medyan_mah",
                    "medyan_fark_yuzde", "U", "p_degeri", "anlamli_p<0.05"])
        for r in sonuclar:
            w.writerow([ETIKET[r["smell"]], r["runsSmelly"], r["runsClean"], r["smelly"][2], r["clean"][2],
                        "" if r["medyan_fark_yuzde"] is None else round(r["medyan_fark_yuzde"], 1),
                        r["u"], "%.6g" % r["pValue"], "evet" if r["pValue"] < 0.05 else "hayir"])


def _p_metni(p):
    return "p < 0,001" if p < 0.001 else "p = %s" % ("%.3f" % p).replace(".", ",")


def _kutu_ciz(ax, ham, r):
    ax.boxplot([ham["smelly"], ham["clean"]], showmeans=False, widths=0.5,
               boxprops={"color": "#444"}, medianprops={"color": "#000", "linewidth": 1.6},
               whiskerprops={"color": "#444"}, capprops={"color": "#444"}, flierprops={"markersize": 4})
    for i, (anahtar, renk) in enumerate((("smelly", "#c0392b"), ("clean", "#2e8b57")), start=1):
        y = ham[anahtar]
        x = np.random.default_rng(i).normal(i, 0.045, len(y))   # tekil ölçümler (üst üste binmesin)
        ax.scatter(x, y, s=14, color=renk, alpha=0.65, zorder=3)
    ax.set_xticks([1, 2], ["Kokulu\n(n=%d)" % r["runsSmelly"], "Temiz\n(n=%d)" % r["runsClean"]])
    ax.set_ylabel("Tahmini güç (mAh)")
    ax.set_title("%s — %s" % (ETIKET[r["smell"]], _p_metni(r["pValue"])), fontsize=11)
    ax.grid(axis="y", alpha=0.25)


def grafik_ciz(veri, sonuclar, cikti):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    yollar = []
    for r in sonuclar:
        fig, ax = plt.subplots(figsize=(4.2, 4.4))
        _kutu_ciz(ax, veri[r["smell"]], r)
        fig.tight_layout()
        yol = os.path.join(cikti, "kutu_%s.png" % r["smell"])
        fig.savefig(yol, dpi=160)
        plt.close(fig)
        yollar.append(yol)
    if sonuclar:
        fig, eksenler = plt.subplots(1, len(sonuclar), figsize=(4.2 * len(sonuclar), 4.4), squeeze=False)
        for ax, r in zip(eksenler[0], sonuclar):
            _kutu_ciz(ax, veri[r["smell"]], r)
        fig.tight_layout()
        yol = os.path.join(cikti, "kutu_hepsi.png")
        fig.savefig(yol, dpi=160)
        plt.close(fig)
        yollar.append(yol)
    return yollar


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--veri", default=os.path.join(KOK, "veri"), help="olcum_*.csv dosyalarının klasörü")
    ap.add_argument("--cikti", default=os.path.join(KOK, "sonuc"))
    a = ap.parse_args()

    yollar = sorted(glob.glob(os.path.join(a.veri, "olcum_*.csv")))
    if not yollar:
        sys.exit("CSV bulunamadı: %s/olcum_*.csv" % a.veri)
    veri, atlanan = csv_oku(yollar)
    sonuclar, uyarilar = analiz_et(veri)
    if not sonuclar:
        sys.exit("Karşılaştırılacak yeterli veri yok. " + "; ".join(uyarilar))

    os.makedirs(a.cikti, exist_ok=True)
    tablo_yaz(sonuclar, os.path.join(a.cikti, "ozet.csv"))
    with open(os.path.join(a.cikti, "ozet.json"), "w", encoding="utf-8") as f:
        json.dump(site_json(sonuclar), f, ensure_ascii=False, indent=2)
        f.write("\n")
    grafikler = grafik_ciz(veri, sonuclar, a.cikti)

    print("Okunan dosyalar:", ", ".join(os.path.basename(y) for y in yollar))
    if atlanan:
        print("Atlanan satır (boş mAh ya da tanınmayan sürüm):", atlanan)
    print()
    print("%-9s %6s %6s %10s %10s %8s %10s" % ("Koku", "kokulu", "temiz", "med.kokulu", "med.temiz", "fark %", "p"))
    for r in sonuclar:
        fark = "" if r["medyan_fark_yuzde"] is None else "%.0f" % r["medyan_fark_yuzde"]
        print("%-9s %6d %6d %10.3f %10.3f %8s %10.4g" % (
            ETIKET[r["smell"]], r["runsSmelly"], r["runsClean"], r["smelly"][2], r["clean"][2], fark, r["pValue"]))
    for u in uyarilar:
        print("UYARI:", u)
    print("\nYazıldı:", os.path.join(a.cikti, "ozet.csv"), os.path.join(a.cikti, "ozet.json"), *grafikler)


if __name__ == "__main__":
    main()
