# measure

## Görev 16: UI senaryoları (üç uygulama)

`senaryo.py`: uygulamayı aç → özelliği başlat → ana ekran → ekranı kapat → bekle.
Düğmeler, UI Automator'ın `uiautomator dump` çıktısından yazılarıyla bulunur.
Ölçüm yapmaz; ölçüm betiği (Görev 19) bunu çağıracak.

```bash
python3 measure/senaryo.py --cihaz $CIHAZ --uygulama wakelock --surum kokulu --sure 60
python3 measure/senaryo.py --cihaz $CIHAZ --uygulama konum    --surum temiz  --sure 60
python3 measure/senaryo.py --cihaz $CIHAZ --uygulama sensor   --surum smelly --sure 60
```

Beklenen: "Ön plan servisi: çalışıyor" yazılır ve betik hatasız biter. Konum uygulamasında
telefonun konumu (GPS) açık olmalı.

## Görev 19: tek komutluk ölçüm turu

`olcum_turu.py`: telefonu kontrol eder (pil %30–80, şarjda değil) → sayaçları sıfırlar →
`senaryo.py` ile senaryoyu çalıştırır → sayaçları okur → CSV'ye bir satır ekler.
Elle müdahale gerekmez.

`enerji_meter.py` (Adapter kalıbı): betik yalnızca `EnergyMeter` arayüzünü (`hazirla`, `oku`)
görür. `BatteryStatsMeter`, adb üzerinden `dumpsys batterystats` okuyan uyarlayıcıdır.
Başka bir ölçer eklemek için yeni bir `EnergyMeter` alt sınıfı yazmak yeter.

```bash
python3 measure/olcum_turu.py --uygulama wakelock --surum kokulu --sure 60
python3 measure/olcum_turu.py --uygulama konum    --surum temiz  --sure 300
python3 measure/olcum_turu.py --uygulama sensor   --surum smelly --sure 300
```

- `--cihaz` boşsa bağlı ilk telefon kullanılır. `--tekrar` boşsa CSV'deki sayıya göre otomatik artar.
- Çıktı: `measure/olcum_<uygulama>.csv` (sütunlar: `smell_id,version,run,mah,energy_mj,wakelock_s,gps_s,sensor_s,battery_level,timestamp`).
  `energy_mj` batterystats'ta yoktur, boş kalır. Ham batterystats `measure/ham/` altına kaydedilir.
- Sensörde "Servisi durdur"a otomatik basılır (`--no-durdur` ile kapatılır); wakelock ve konumda basılmaz.

## Görev 22: tekrarlı ölçüm

`tekrarli.py`: bir uygulamanın iki sürümünü her biri N kez, **karışık sırayla** ölçer
(sıra `--tohum` ile tekrarlanabilir). Turlar arası 2 dk dinlenir, Mac uyumaz (`caffeinate`).
Kaldığı yerden devam eder: yarıda kesilirse aynı komutu tekrar çalıştır, CSV'de olan turlar atlanır.

```bash
python3 measure/tekrarli.py --uygulama wakelock --tekrar 10
python3 measure/tekrarli.py --uygulama konum    --tekrar 10
python3 measure/tekrarli.py --uygulama sensor   --tekrar 10   # ivmeölçeri çalışan telefonla
```

Ham veri: `measure/veri/olcum_<uygulama>.csv` (depoya girer). Önce kısa deneme:
`--tekrar 1 --sure 60 --dinlenme 20 --csv /tmp/deneme.csv`.
Ölçüm sırasında telefona dokunma, şarja takma; pil %30–80 arasında olmalı.

## Görev 25: istatistik ve grafikler

`analiz.py`: `measure/veri/olcum_*.csv` dosyalarını okur; her koku için kokulu ve temiz sürümün
tahmini güç tüketimini (mAh) karşılaştırır: beş sayı özeti (min, Q1, medyan, Q3, max),
iki yönlü **Mann-Whitney U** testi (p < 0,05 anlamlı), kutu grafiği.

```bash
pip install -r measure/requirements.txt     # bir kez (numpy, scipy, matplotlib)
python3 measure/analiz.py
```

Çıktı `measure/sonuc/` klasörüne yazılır ve Ayşe'ye (K2) verilir:
- `ozet.json`: sitenin okuduğu biçim (`web/src/domain/types.ts` içindeki `MeasurementResult[]`)
- `ozet.csv`: sonuç tablosu (medyanlar, % fark, U, p)
- `kutu_wakelock.png`, `kutu_location.png`, `kutu_sensor.png`, `kutu_hepsi.png`

Bir kokuda iki gruptan birinde 2'den az tur varsa o koku atlanır; 10'dan az tur varsa uyarı verir.
`wakelock_s` sütunu bu analizde kullanılmaz: batterystats'ın wakelock sayacı turlar arasında
tutarsız çıkabiliyor (aynı sürümde 32 sn ile 60 sn); güvenilir ölçü mAh'tır.
