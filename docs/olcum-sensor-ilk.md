# İlk elle ölçüm: sensör uygulaması (Görev 13)

Sorumlu: Merve (K3). Ölçüm: Meral (K1), 18 Aralık 2026.
Merve'nin telefonunda ivmeölçer çalışmadığı için ölçüm Meral'in telefonunda yapıldı.

## Neden ilk deneme yeniden yapıldı
- Ölçülen uygulama WakeLock'tu; görev sensör uygulamasını ölçmekti.
- Her sürüm yalnızca 1 kez ölçülmüştü, karşılaştırma ve gözlem yoktu.
- CSV başlığı satırlarla uyuşmuyordu; betik WakeLock'a ve Doze'u kapatmaya bağlıydı.
- Eski senaryo (servisi çalışır bırak) iki sürümde de aynı davranır: `unregisterListener()` yalnızca `onDestroy()` içinde olduğundan, servis hiç durdurulmazsa sızıntı oluşmaz.

## Düzeltilen senaryo
Aç → "Sensoru baslat" → "Servisi durdur" → ana ekran → ekran kapat → 300 sn bekle.
Kokulu sürümde dinleyici bırakılmaz; temiz sürümde bırakılır. Kontrol grubunda servis açık kalır (iki sürüm aynı çıkmalı).

Bu ölçümde senaryo **elle** uygulandı (`measure/olcum.py` kullanılmadı). Düğmelere telefonda
elle dokunuldu, ölçüm değerleri aşağıdaki `adb` komutlarıyla okundu.

## Ortam
Telefon modeli: Samsung Galaxy A56 · Android: 17 · Tarih: 18.12.2026 ·
Parlaklık/ağ sabit: kontrol edilmedi (ölçüm süresince ekran kapalıydı)

- Bağlantı: USB kablosu (kablosuz adb değil). Telefon kabloyla şarj olduğu için ölçüm
  süresince `dumpsys battery unplug` ile "şarjda değil" durumuna alındı. Bu yüzden
  pil yüzdesi değişimi anlamlı değildir; karşılaştırma `batterystats` tahminleriyle yapıldı.
- Başlangıç pil seviyesi: %57 (%30–80 aralığında).
- Uygulama sürümü: `apps/sensor`, `dev` dalı, `0f4c9e4` commit'i (Görev 12: Android 12+ için
  `HIGH_SAMPLING_RATE_SENSORS` izni eklendi). **clean ve smelly sürümlerinde başka bir
  değişiklik yapılmadı.**
- uid: smelly `10417` (`u0a417`), clean `10418` (`u0a418`).
- Telefonun ivmeölçeri: `ICM42632M Accelerometer`, istenen örnekleme aralığı 2000 µs (500 Hz).
- Samsung'un "Otomatik Engelleyici" özelliği USB hata ayıklamayı engellediği için ölçüm
  boyunca kapatıldı.

## Kullanılan komutlar (PowerShell, `adb` = `$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe`)

```powershell
# hazırlık (her sürümden önce)
adb shell am force-stop com.wattsmell.sensorsmell.smelly
adb shell am force-stop com.wattsmell.sensorsmell.clean
adb shell dumpsys battery | Select-String "level"          # %30-80 kontrolü
adb shell dumpsys battery unplug                            # yalnızca ilk ölçümden önce
adb shell dumpsys batterystats --reset

# telefonda elle: aç -> Sensoru baslat -> Servisi durdur -> ana ekran -> ekranı kapat -> 300 sn bekle

# okuma (ekran açıldıktan sonra)
adb shell dumpsys sensorservice | Select-String "10417"     # clean için 10418
adb shell dumpsys batterystats com.wattsmell.sensorsmell.smelly | Select-String -Pattern "UID u0a417:", "Sensor 1:" -Context 0,3

# bitiş
adb shell dumpsys battery reset                             # ya da telefonu yeniden başlat
```

## Sonuç (medyan, tahmini mAh)
| Sürüm | Tekrar | Tahmini mAh | Sensör mAh | Sensör sn | Ekran kapalıyken sensör açık? |
|---|---|---|---|---|---|
| smelly (durdur) | 1 | 0,242 | 0,00379 | 383,4 | evet (kayıt açık, erişim kesik) |
| clean (durdur) | 1 | 0,215 | 0,00022 | 3,0 | hayır |
| smelly (açık, kontrol) | yapılmadı | | | | |
| clean (açık, kontrol) | yapılmadı | | | | |

- **Tekrar sayısı 1 olduğu için "medyan" tek ölçümün değeridir.** Tekrarlı ölçümler Görev 22'de yapılacak.
- "Tahmini mAh": `batterystats` çıktısındaki `UID u0a4xx:` satırının toplamı.
- "Sensör sn": `Sensor 1:` (ivmeölçer) satırındaki `realtime` süresi.
- Ham değerler: `measure/sensor_ilk_olcum_meral.csv` ve `measure/sensor_ilk_olcum_meral.ek.csv`
  (Merve'nin `olcum.py` sütunlarıyla aynı). Büyük `batterystats` çıktıları commitlenmedi.

### Ayrıntılı `batterystats` değerleri

| | smelly (u0a417) | clean (u0a418) |
|---|---|---|
| Toplam (mAh) | 0,242 | 0,215 |
| Ön planda (fg) | 0,0388 (25,5 sn) | 0,0252 (13,1 sn) |
| Arka planda (bg) | 0,0592 | 0,0138 |
| Önbellekte (cached) | 0,144 (6 dk 5,7 sn) | 0,114 (5 dk 57,7 sn) |
| İşlemci (cpu) | 0,239 | 0,153 |
| Ekran payı (screen) | — | 0,0616 |
| Sensör (sensors) | 0,00379 | 0,000216 |
| Ekran kapalıyken işlemci | 0,0892 | 0,112 |
| Ekran kapalıyken sensör | 0,00291 | 0,000204 |
| `Sensor 1` realtime | 6 dk 23,4 sn | 3,0 sn |

### İvmeölçerin gerçekten kaydedildiğinin kanıtı (`dumpsys sensorservice`)

smelly: kayıt var, bırakma (`-`) satırı yok, bağlantı açık ama uygulama dondurulmuş:
```
Client 11 [PID: 25919, UID: 10417, IsFrozen: true]
  com.wattsmell.sensorsmell.SensorService | WakeLockRefCount 0 | uid 10417 | ... | has sensor access: false
21:21:45 + 0x00000001 pid=25919 uid=10417 samplingPeriod=    2000us ... result=OK (sensor, package): (ICM42632M Accelerometer, com.wattsmell.sensorsmell.SensorService)
```

clean: kayıttan 3 sn sonra bırakılmış, açık bağlantı yok:
```
21:32:29 - 0x00000001 pid=28697 uid=10418 samplingPeriod=   N/A  us ... result=OK (sensor, package): (ICM42632M Accelerometer, com.wattsmell.sensorsmell.SensorService)
21:32:26 + 0x00000001 pid=28697 uid=10418 samplingPeriod=    2000us ... result=OK (sensor, package): (ICM42632M Accelerometer, com.wattsmell.sensorsmell.SensorService)
```

`result=OK` satırları ivmeölçerin iki sürümde de başarıyla kaydedildiğini gösterir.
Uygulamanın yazdığı `kayit=true` log satırı bu ölçümde alınamadı, çünkü logcat ölçüm
sırasında kaydedilmedi. Aynı uygulamanın
emülatördeki (API 37) denemesinde `D SensorSmell: ... kayit=true` satırı görülmüştü.

## Gözlemler
- **Fark görünüyor mu?** Sensör tarafında **evet**: smelly'de ivmeölçer servis durdurulduktan
  sonra da açık sayıldı (6 dk 23 sn ↔ 3 sn) ve sensör payı yaklaşık 17 kat yüksek çıktı.
  **Toplam pil tüketiminde fark küçük** (0,242 ↔ 0,215 mAh, ~%13) ve tek ölçümle güvenilir
  değil: işlemci payı iki ölçümde de baskın ve gürültülü (ekran kapalıyken işlemci payı
  clean'de smelly'den yüksek çıktı). Ön planda geçen süreler de eşit değildi (25,5 ↔ 13,1 sn).
- **Toplam farkın küçük olmasının nedeni:** Servis durunca uygulama arka plana düşüyor ve
  Samsung (Android) süreci donduruyor (`IsFrozen: true`) ve sensör erişimini kesiyor
  (`has sensor access: false`). Sensör kaydı açık kalsa da olaylar uygulamaya gitmediği için
  işlemci uyanmıyor; asıl pil kaybı oluşmuyor. Emülatörde (API 37) 30 sn sonra bile erişim
  kesilmemişti; gerçek telefonda kesildi.
- **Karar:** Senaryo **değiştirilmedi.** Fark sensör süresinde ve sensör payında açıkça
  görülüyor; toplam pil farkının küçük olması raporda (Görev 30) sınırlılık ve bulgu olarak
  yazılacak ("yeni Android sürümleri arka plandaki uygulamayı dondurarak bu kokunun etkisini
  azaltıyor"). Ekip, sunumda daha büyük bir pil farkı göstermek isterse iki sürümde de aynı ön
  plan servisi açık kalıp "Durdur" yalnızca sensör işini durduracak şekilde uygulama
  değiştirilebilir.
- **Görev 22 için notlar:** her sürüm en az 3 kez ve karışık sırayla ölçülmeli; ön planda geçen
  süre sabitlenmeli (otomatik dokunma); kontrol grubu (`--senaryo acik`) da ölçülmeli.
