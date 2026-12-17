# Motorun açık kaynak uygulamalarda değerlendirilmesi (Görev 24)

Sorumlu: Meral (K1) · Tarih: 17 Aralık 2026 · Motor sürümü: 0.1.0

Bu belge rapordaki (Görev 28) değerlendirme bölümünün temelidir.

## 1. Amaç

Motoru şimdiye kadar yalnızca kendi yazdığımız örneklerle (her koku için 5 kokulu +
5 temiz) ve ekibin üç örnek uygulamasıyla denedik. Bu görevde motorun **başkalarının
yazdığı gerçek uygulamalarda** ne kadar doğru uyarı verdiğini ölçtük.

## 2. Seçilen uygulamalar

WakeLock, konum ya da sensör kullandığı bilinen, GitHub'da açık kaynak beş Android uygulaması:

| Uygulama | Türü | İlgili koku | İncelenen commit | Java/Kotlin dosyası |
|---|---|---|---|---|
| [GPSLogger](https://github.com/mendhak/gpslogger) | GPS kayıt | Konum | `9d31dcd` (2026-12-11) | 145 |
| [Pedometer](https://github.com/j4velin/Pedometer) | Adım sayar | Sensör | `bcc37c9` (2026-10-13) | 44 |
| [AntennaPod](https://github.com/AntennaPod/AntennaPod) | Podcast | WakeLock, sensör | `3ba7f7d` (2026-12-16) | 635 |
| [OpenTracks](https://github.com/OpenTracksApp/OpenTracks) | Spor takibi | Hepsi | `3c23a9f` (2025-08-24) | 276 |
| [StreetComplete](https://github.com/streetcomplete/StreetComplete) | Harita düzenleme | Konum | `3574168` (2026-12-16) | 1697 |
| **Toplam** | | | | **2797** |

## 3. Yöntem

İki aşamada ölçüm yapıldı.

**Aşama A: Güncel sürümler.** Motor her uygulamanın son sürümünde çalıştırıldı. Ayrıca
bütün açma çağrıları (`newWakeLock`, `acquire`, `requestLocationUpdates`, `registerListener`)
`grep` ile elle bulundu ve her birinin kapatılıp kapatılmadığına bakıldı. Böylece motorun
hem verdiği uyarılar hem de **kaçırdığı** durumlar kontrol edildi.

**Aşama B: Uygulamaların geçmişi.** Güncel sürümler iyi bakılmış projeler olduğu için
kokulu kod içermeyebilir. Bu yüzden literatürdeki yöntemle (DroidLeaks, Liu ve ark. 2016)
geçmişe bakıldı: Dört uygulamanın bütün geçmişinde, bir dosyaya kapatma satırı
(`release`, `unregisterListener`, `removeUpdates`, `removeLocationUpdates`) **ekleyen**
commit'ler bulundu. Her biri için dosyanın commit öncesi ve sonrası hâli motordan geçirildi.
Bu işi `engine/degerlendirme/gecmis_tara.py` betiği yapar.

Her uyarı ve her uyarısız aday elle incelenip şu sınıflardan birine konuldu:

| Sınıf | Anlamı |
|---|---|
| Doğru pozitif (DP) | Motor uyardı, kodda gerçekten koku var |
| Yanlış pozitif (YP) | Motor "kesin" (`confirmed`) dedi, kodda koku yok |
| Şüpheli, sorun yok | Motor "şüpheli" (`suspicious`) dedi, elle bakınca sorun yok |
| Doğru negatif (DN) | Motor uyarmadı, kodda koku yok |
| Yanlış negatif (YN) | Motor uyarmadı, kodda koku var |

## 4. Sonuçlar

### Aşama A: Güncel sürümler

| Uygulama | Açma çağrısı | Motorun uyarısı | Elle kontrol |
|---|---|---|---|
| GPSLogger | 4 (konum) | 0 | 4'ü de `stopGpsManager` / `stopPassiveManager` içinde kapatılıyor |
| Pedometer | 2 (sensör) | 0 | İkisi de `onDestroy` / `pause` / `onCleared` içinde kapatılıyor |
| AntennaPod | 1 (sensör) | 0 | `pause()` içinde kapatılıyor |
| OpenTracks | 1 WakeLock, 1 konum, 1 sensör | 0 | WakeLock ayrı `releaseWakeLock` metodunda, diğerleri `stop` / `disconnect` içinde kapatılıyor |
| StreetComplete | 0 | 0 | — |
| **Toplam** | **9** | **0** | **9 doğru negatif, 0 yanlış negatif** |

Ek gözlemler:
- AntennaPod'daki iki `Semaphore.acquire()` çağrısı WakeLock sanılmadı (doğru).
- AntennaPod'da bir `WifiLock.acquire()` var. WifiLock projenin üç kokusu dışında kaldığı
  için motor ona bakmıyor (bkz. Bölüm 6).
- StreetComplete'te 1697 dosyanın 24'ü (%1,4) tree-sitter Kotlin dilbilgisiyle tam
  ayrıştırılamadı. Bu dosyalar `errors` listesinde bildirildi, analiz devam etti.
- Süre: En büyük uygulama (StreetComplete, 1697 dosya) yaklaşık 3,7 saniyede tarandı.

### Aşama B: Geçmişteki "kapatma eklendi" commit'leri

Dört uygulamada **34** aday (commit × dosya) bulundu.

| Sonuç | Sayı | Açıklama |
|---|---|---|
| Uyarı yok, commit öncesinde de kapatma vardı | 31 | Yeniden adlandırma, biçimlendirme, yeni özellik eklenmesi ya da başka bir hatanın düzeltilmesi. Kod zaten kokulu değildi: **doğru negatif** |
| "Şüpheli" uyarı, elle bakınca sorun yok | 3 | Aşağıda açıklandı |
| "Kesin" uyarı | 0 | — |

Üç şüpheli uyarı:

1. **OpenTracks `b5bf3aa`, `SystemUtils.java`:** Kilidi alan bir yardımcı metot. Kilit
   parametre olarak geliyor ve başka bir dosyada (`TrackRecordingService`) bırakılıyor.
   Motorun "başka sınıfta bırakılıyor olabilir" uyarısı doğru bir tespit.
2. **OpenTracks `f0eb856` ve `57bcded`, `MyTracksLocationManager.java`:** Konumu açan ve
   kapatan iki ayrı metodu olan bir sarmalayıcı sınıf. Dinleyici iki yerde farklı adla
   geçiyor (bir alan ↔ bir metot parametresi). Motor ikisinin aynı nesne olup olmadığını
   bilemediği için "şüpheli" diyor.

### Özet

| | Sayı |
|---|---|
| Taranan dosya | 2797 güncel + 34 geçmiş sürüm |
| Kesin (`confirmed`) uyarı | 0 |
| Yanlış pozitif (kesin) | **0** (Bölüm 5'teki düzeltmelerden sonra) |
| Şüpheli uyarı | 3, üçü de elle bakınca sorun değil |
| Doğru negatif | 9 açma çağrısı + 31 geçmiş aday |
| Doğru pozitif | **0**: bu uygulamalarda gerçek bir "hiç kapatılmayan kaynak" kokusu bulunamadı |
| Yanlış negatif (kapsam içi) | 0 |
| Yanlış negatif (kapsam dışı) | 1 (Bölüm 6) |

**Yorum:** İncelenen uygulamalarda motor **hiç yanlış "kesin" uyarı vermedi**. Emin
olamadığı üç durumu doğru şekilde "şüpheli" olarak işaretledi. Ancak bu beş uygulamanın
güncel sürümlerinde ve incelenen geçmişinde motorun kapsamına giren gerçek bir koku yoktu.
Bu yüzden bu çalışma **yanlış alarm oranını** ölçebildi, **yakalama oranını** ölçemedi.
Yakalama yeteneği şimdilik kendi örneklerimizle (15 kokulu örneğin 15'i) ve ekibin üç
örnek uygulamasıyla (3'te 3) gösterildi.

## 5. Değerlendirme sırasında bulunan ve düzeltilen hatalar

Bu çalışmanın asıl kazancı motordaki üç hatanın bulunup düzeltilmesi oldu. Her biri için
`engine/tests/test_gercek_kaliplar.py` dosyasına aynı kalıbı gösteren kısa bir test eklendi.
Eski kurallar bu testlerin 3'ünde başarısız oluyor, yeni kurallar hepsini geçiyor.

| # | Nerede görüldü | Sorun | Düzeltme |
|---|---|---|---|
| 1 | AntennaPod `2467046`, `stayAwake` metodu | `acquire()` ve `release()` ayrı `if` / `else` dallarındayken motor "hata olursa bırakılmaz" diye **kesin yanlış uyarı** verdi | `WakeLockNotReleasedOnError` artık yalnızca `acquire` ve `release` aynı blokta art arda geldiğinde ve aralarında en az bir ifade olduğunda uyarı veriyor |
| 2 | OpenTracks `f0eb856`, sarmalayıcı sınıf | Kapatma farklı adlı bir parametreyle yapıldığı hâlde motor **kesin yanlış uyarı** verdi. Sebep: "başka yerde kapatılabilir mi?" kararı yalnızca dinleyiciye değil, çağrının **bütün argümanlarına** bakılarak veriliyordu | Karar artık yalnızca dinleyici argümanına bakılarak veriliyor. Dosyada adı bilinmeyen bir dinleyiciyi kapatan çağrı varsa bulgu "şüpheli" oluyor |
| 3 | OpenTracks `b5bf3aa` | Şüpheli WakeLock bulgusunun önemi "yüksek"ti, diğer kurallarda "orta" | Şüpheli bulguların önemi en fazla "orta" |

Ayrıca konum kuralında dinleyici argümanının bulunması sağlamlaştırıldı:
`LocationManagerCompat.requestLocationUpdates(lm, ..., handler::post, this)` gibi
çağrılarda artık dinleyici doğru olarak `this` seçiliyor.

## 6. Sınırlılıklar

- **Yanlış zamanda bırakma (kapsam dışı yanlış negatif):** AntennaPod `2467046`
  ("Release WakeLock when it isn't needed") gerçek bir enerji düzeltmesi. Düzeltmeden önce
  kilit, oynatıcı duraklatıldığında da tutuluyordu. `release()` vardı ama yalnızca oynatıcı
  kapatılırken çağrılıyordu. Motor yalnızca "hiç bırakılmıyor" ve "hata olursa
  bırakılmıyor" durumlarına baktığı için bunu yakalayamaz. Bunun için kodun ne zaman
  çalıştığını anlayan, daha derin bir analiz gerekir (Pathak ve ark. 2012).
- **Türler çözülmüyor:** Dinleyici farklı adlarla taşındığında (sarmalayıcı sınıflar)
  motor aynı nesne olup olmadığını bilemez. Bu durumda "şüpheli" der.
- **WifiLock gibi benzer kaynaklar** kapsam dışında. Aynı "aç–kapat" tabanıyla kolayca
  eklenebilir.
- **Ayrıştırma:** Yeni Kotlin sözdiziminin bir kısmı tree-sitter-kotlin ile
  ayrıştırılamıyor (StreetComplete'te dosyaların %1,4'ü).
- **Örneklem:** Beş uygulama iyi bakılan, popüler projeler. Gerçek kokular daha çok küçük
  ve az bakılan uygulamalarda beklenir. Yakalama oranını ölçmek için, düzeltilmiş kaynak
  sızıntılarından oluşan bir veri setiyle (DroidLeaks) değerlendirme yapılabilir.

## 7. Tekrar üretmek için

```bash
git clone https://github.com/mendhak/gpslogger.git      # diğerleri için de aynısı
git -C gpslogger checkout 9d31dcd
python -m engine.analiz gpslogger --proje GPSLogger > gpslogger.json
python engine/degerlendirme/gecmis_tara.py gpslogger . > gpslogger_gecmis.json
```
