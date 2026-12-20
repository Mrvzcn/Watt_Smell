# Tekrarlı ölçüm: sensör uygulaması (Görev 22)

Sorumlu: Merve (K3). Ölçüm: Meral (K1), 19–20 Aralık 2026.
Merve'nin telefonunda ivmeölçer çalışmadığı için ölçüm Meral'in telefonunda yapıldı.
İlk elle ölçüm (Görev 13): [`olcum-sensor-ilk.md`](olcum-sensor-ilk.md).

## Ortam
- Telefon: Samsung Galaxy A56 · Android 17 · ivmeölçer `ICM42632M Accelerometer`
- Bağlantı: kablosuz adb (telefon şarjda değil, gerçekten pilden çalıştı)
- Pil: ölçüm boyunca %79 → %74 (%30–80 aralığında)
- Uygulama: `apps/sensor`, `smelly` ve `clean` varyantları, Görev 12 sürümü. Uygulamada değişiklik yapılmadı.
- Ölçüm aracı: `measure/olcum_turu.py` (Görev 19, `EnergyMeter` → `BatteryStatsMeter`).
  Android 14+ için bir düzeltme yapıldı, aşağıya bakın.

## Yöntem
- Senaryo (her tur): uygulamayı kapat → `batterystats` sıfırla → aç → "Sensoru baslat" →
  "Servisi durdur" → ana ekran → ekranı kapat → **300 sn** bekle → oku. Düğmelere betik dokundu,
  elle müdahale yok.
- **Her sürüm 10 kez**, **rastgele sırayla** (PowerShell `Get-Random`), turlar arasında 120 sn dinlenme.
  Sıra: [`measure/olcum_sensor_meral_sira.txt`](../measure/olcum_sensor_meral_sira.txt).
- 2. turda kablosuz bağlantı koptu (muhtemelen Samsung'un Otomatik Engelleyici özelliği 30 dk sonra kendiliğinden
  açıldı). Bağlantı yenilenip **aynı sıranın 2. turundan** devam edildi; 1. turun kaydı korundu.
- Ham veri: [`measure/veri/olcum_sensor.csv`](../measure/veri/olcum_sensor.csv) (20 satır, `olcum.py` sütunları;
  Görev 25'te `measure/olcum_sensor_meral.csv` adından taşındı).
  Ham `batterystats` çıktıları `measure/ham/` altında kaldı, depoya girmedi.
- `sensor_s`: Samsung, sensör satırında önce `blamed realtime`, sonra `realtime` yazar
  (ör. `5m 57s blamed realtime, 6m 23s realtime`). Betik **ilk süreyi** okur. Görev 13'teki elle
  ölçümde ikinci süre yazılmıştı; bu yüzden iki belgedeki saniyeler doğrudan karşılaştırılamaz.

## Sonuç
Fark yüzdeleri ekip kararıyla tek yönde verilir: **"temiz sürüm kokuluya göre %X daha az tüketiyor"**
(kokulu sürüm baz alınır).

| Sürüm | Tekrar | Tahmini mAh, medyan | mAh, ortalama ± ss | mAh, en az – en çok | Sensör sn, medyan | Sensör sn, en az – en çok |
|---|---|---|---|---|---|---|
| smelly | 10 | **0,247** | 0,457 ± 0,354 | 0,230 – 1,080 | **314,2** | 156,9 – 315,3 |
| clean | 10 | **0,165** | 0,397 ± 0,312 | 0,159 – 0,858 | **4,2** | 4,0 – 8,6 |

Mann–Whitney U testi (iki yönlü):
- **Sensör süresi:** U = 100, **p = 0,0002**. Smelly'nin 10 turunun hepsi clean'in 10 turunun
  hepsinden yüksek.
- **Toplam mAh:** U = 70, **p = 0,14**. Temiz sürüm medyanda **%33 daha az** tüketiyor (0,165 ↔ 0,247 mAh),
  ama fark istatistiksel olarak anlamlı değil.

## Gözlemler
- **Koku açıkça ölçüldü.** Servis durdurulduktan sonra smelly sürümde ivmeölçer 5 dakikalık
  beklemenin tamamında uygulamanın hesabına yazıldı; clean'de yalnızca Başlat–Durdur arası
  (~4–8 sn). Fark 10 turun 10'unda aynı yönde.
- **Toplam pil tüketiminde fark tutarlı ama küçük ve gürültülü.**
  - Turların çoğunda değerler dar bir bantta: smelly ~0,23–0,25 mAh (7 tur), clean ~0,16–0,17 mAh
    (6 tur). Bu turlarda temiz sürüm yaklaşık **%33 daha az** tüketiyor (0,162 ↔ 0,241 ortalama).
  - Ama **iki sürümde de** bazı turlar 0,6–1,1 mAh çıktı (smelly'de 3, clean'de 4 tur). Bu yüksek
    değerler sürümle ilgili görünmüyor; telefonun o turda arka planda yaptığı başka işlerden
    (eşitleme, sistem bakımı vb.) kaynaklanması muhtemel. Bu turlar yüzünden ortalamalar birbirine
    yaklaşıyor ve fark istatistiksel olarak anlamlı çıkmıyor.
- **Neden fark daha büyük değil?** Görev 13'te görüldüğü gibi Samsung, servis durunca uygulamayı
  donduruyor (`IsFrozen: true`) ve sensör erişimini kesiyor (`has sensor access: false`). Sensör
  kaydı açık kalsa da olaylar uygulamaya gitmediği için işlemci sürekli uyanmıyor.
- **Sensör süresi iki kümede toplanıyor** (smelly: ~157 ya da ~314 sn; clean: ~4 ya da ~8 sn).
  Samsung'un `blamed realtime` değeri, sensörü aynı anda kullanan başka bir istemci varsa süreyi
  aralarında paylaştırıyor gibi görünüyor; yarıya inen turlar bununla uyumlu. Sonucu değiştirmiyor:
  iki kümede de smelly clean'den yaklaşık 18–79 kat fazla.
- **Kontrol grubu** (servis açık bırakılır, iki sürüm aynı çıkmalı) bu ölçümde yapılmadı.

## Ölçüm aracında yapılan düzeltme
Android 14+ (bu telefonda Android 17) `dumpsys package` çıktısında uid satırını `userId=` yerine
`appId=` olarak yazıyor. Betik `userId=` aradığı için uid'i bulamıyor ve ilk adımda duruyordu.
- `measure/olcum.py` (`uid_bul` ve `grep` komutu) ve `measure/enerji_meter.py` (`_uid_ad`)
  artık ikisini de tanıyor. Eski Android sürümlerinde davranış değişmedi.
- `measure/tests/test_olcum.py`: Android 17 çıktısıyla yeni test. `pytest measure/tests`: 23 test geçiyor.

## Rapor (Görev 30) için öneri
> Sensör kokusu gerçek telefonda tekrarlanabilir biçimde ölçüldü: servis durdurulduktan sonra
> kokulu sürümde ivmeölçer 5 dakika boyunca açık kaldı (10/10 tur, p < 0,001). Toplam pil
> tüketiminde temiz sürüm medyanda %33 daha az tüketse de fark istatistiksel olarak anlamlı değildi (p = 0,14), çünkü
> yeni Android sürümleri arka plana düşen uygulamayı dondurarak kokunun pil etkisini büyük ölçüde
> azaltıyor ve tek tek turlardaki arka plan etkinliği ölçümü gürültülü hâle getiriyor.
