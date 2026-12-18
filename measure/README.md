# measure

Ölçüm betikleri. Telefon kablosuz adb ile bağlı, şarjda değil, pil %30-80 olmalı.

## Görev 13: ilk elle ölçüm (sensör)

Uygulamaları kurun (`apps/sensor`, `smelly` ve `clean` varyantları), sonra:

```bash
CIHAZ=192.168.1.100:38655
# önce kısa deneme
python3 measure/olcum.py --cihaz $CIHAZ --surum smelly --sure 60
# gerçek ölçüm: karışık sırayla, her sürüm en az 3 kez, 300 sn
n=0
for s in smelly clean clean smelly smelly clean; do
  python3 measure/olcum.py --cihaz $CIHAZ --surum $s --sure 300 --tekrar $((++n))
  sleep 120
done
# kontrol grubu (servis açık bırakılır, iki sürüm AYNI olmalı)
python3 measure/olcum.py --cihaz $CIHAZ --surum smelly --senaryo acik
python3 measure/olcum.py --cihaz $CIHAZ --surum clean  --senaryo acik
```

Sonuçlar `sensor_ilk_olcum.csv` dosyasına (D-17 sütunları; ek bilgiler `.ek.csv`) eklenir, ham çıktılar `ham/` klasörüne yazılır.
Bulguları `docs/olcum-sensor-ilk.md` dosyasına yazın. Testler: `pytest measure/tests`.
