# Konum örnek uygulaması (Görev 11)

Tek proje, iki sürüm (flavor). Ekran, ön plan servisi ve izinler iki sürümde de aynıdır;
tek fark `KonumTakibi.kt` içindeki `removeUpdates()` satırıdır.

| Sürüm | Paket | Davranış |
|---|---|---|
| `kokulu` | `com.wattsmell.konum.kokulu` | GPS'ten saniyede bir konum ister, isteği **hiç kapatmaz** |
| `temiz` | `com.wattsmell.konum.temiz` | Aynı isteği yapar, **30 saniye sonra** `removeUpdates()` ile kapatır |

Konum API'si: Android'in kendi `LocationManager` sınıfı (Google Play Services gerekmez).

## Dosyalar

- `app/src/main/.../MainActivity.kt` – "Konum takibini başlat" ve "Durdur" düğmeleri (Görev 16 bu yazıları kullanır)
- `app/src/main/.../KonumServisi.kt` – ön plan servisi (`foregroundServiceType="location"`)
- `app/src/kokulu/.../KonumTakibi.kt` – sorunlu sürüm
- `app/src/temiz/.../KonumTakibi.kt` – temiz sürüm

## Telefonda deneme

Android Studio'da `apps/konum` klasörünü açın. Sol alttaki **Build Variants** penceresinden
`kokuluDebug` veya `temizDebug` seçip çalıştırın. Komut satırından:

```
gradlew installKokuluDebug
gradlew installTemizDebug
```

İzinleri elle vermeden (UI Automator için) önceden vermek:

```
adb shell pm grant com.wattsmell.konum.kokulu android.permission.ACCESS_FINE_LOCATION
adb shell pm grant com.wattsmell.konum.temiz android.permission.ACCESS_FINE_LOCATION
```

Doğrulama: "Konum takibini başlat"a basın, 40 saniye bekleyin, sonra:

```
adb shell dumpsys location | findstr wattsmell
```

- kokulu: istek hâlâ listede görünür (GPS açık).
- temiz: 30 saniyeden sonra istek listeden kalkar.

Logları izlemek için: `adb logcat -s KonumTakibi`
