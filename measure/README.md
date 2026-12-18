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
