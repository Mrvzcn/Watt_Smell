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
