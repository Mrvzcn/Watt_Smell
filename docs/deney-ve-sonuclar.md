# Deney düzeni ve sonuçlar

Sorumlu: Merve (K3) · Görev 30

Bu belge rapordaki "Deney ve sonuçlar" bölümünün temelidir. **Taslak:** Üç kokunun sonuçları
gerçek ölçümlerdir; metin gözden geçirilip rapora aktarılacaktır.

## Soru ve yöntem

**Soru:** Aracın bulduğu bir kokuyu düzeltmek, telefonun pil tüketimini gerçekten azaltıyor mu?

Her koku için bir örnek uygulamanın iki sürümü yazıldı (`apps/`): **kokulu** sürüm kaynağı
(WakeLock, konum güncellemesi, sensör dinleyicisi) bırakmaz; **temiz** sürüm kaynağı bırakır.
İki sürüm aynı senaryoda, aynı telefonda ölçüldü ve karşılaştırıldı.

| Koku | Kokulu sürüm | Temiz sürüm |
|---|---|---|
| WakeLock | `acquire()` çağrılır, hiç `release()` edilmez | 10 sn sonra `try/finally` ile bırakılır |
| Konum | `requestLocationUpdates` çağrılır, hiç kapatılmaz | 30 sn sonra `removeUpdates` ile kapatılır |
| Sensör | ivmeölçer dinleyicisi hiç bırakılmaz | `onDestroy()` içinde `unregisterListener()` |

## Ölçüm düzeni

- **Telefonlar:** WakeLock ve konum: Samsung Galaxy A51 (SM-A515F), Android 13.
  Sensör: Samsung Galaxy A56, Android 17 (Merve'nin telefonunda ivmeölçer çalışmadığı için
  sensör ölçümü Meral'in telefonunda yapıldı). Sensör ölçümü 19.12.2026 22:13 – 20.12.2026 00:47 arasında, 10 + 10 tur, pil %79 → %74 (Meral Yavuztürk, `docs/olcum-sensor-tekrarli.md`).
- **Bağlantı:** Kablosuz adb (telefon şarjda değil, ölçüm sırasında kablo takılı değil).
- **Pil:** Her turdan önce betik pilin %30–80 arasında ve telefonun şarjda olmadığını denetler.
- **Senaryo (otomatik, UI Automator):** uygulama kapatılır ve izinler verilir → uygulama açılır →
  "Başlat" düğmesine dokunulur → ön plan servisinin çalıştığı denetlenir → ana ekran → ekran
  kapatılır → **300 sn bekle** → ekran açılır → sayaçlar okunur. Elle müdahale yoktur
  (`measure/senaryo.py`, `measure/olcum_turu.py`).
- **Tekrar:** Her sürüm için **10 tur**. Turlar **karışık sırayla** yapıldı, turlar arasında 120 sn
  dinlenme. WakeLock ve konumda sıra `measure/tekrarli.py` ile (tohum 22); sensörde PowerShell
  `Get-Random` ile üretildi (`measure/olcum_sensor_meral_sira.txt`).
- **Ölçü:** Uygulamanın `dumpsys batterystats` ile **tahmini güç tüketimi (mAh)**. Her turdan
  önce `batterystats --reset` yapıldı. Ek olarak GPS ve wake lock süreleri kaydedildi.
- **Ham veri:** `measure/veri/olcum_<koku>.csv`. Geçersiz sayılan turlar `measure/veri/gecersiz_turlar.csv`
  dosyasında nedenleriyle birlikte duruyor.
- **Tarihler:** WakeLock 19.12.2026 13:36–15:55, konum 19.12.2026 19:39–22:10.

## İstatistik

Tahmini güç (mAh) iki sürüm arasında karşılaştırıldı. **Mann-Whitney U testi** (iki yönlü)
kullanıldı: tur sayısı az olduğu ve dağılım biçimi bilinmediği için normal dağılım varsayımı
gerektirmeyen bir test seçildi. Anlamlılık eşiği p < 0,05. Özet olarak medyan ve beş sayı özeti
(en küçük, Q1, medyan, Q3, en büyük) verilir. Hesap: `measure/analiz.py`; çıktılar `measure/sonuc/`.

## Sonuçlar

| Koku | Kokulu medyan (mAh) | Temiz medyan (mAh) | Fark | Tur | p |
|---|---|---|---|---|---|
| WakeLock | 0,451 | 0,113 | %75 | 10 + 10 | 0,0002 |
| Konum | 4,815 | 0,563 | %88 | 10 + 10 | 0,0002 |
| Sensör (tahmini güç) | 0,247 | 0,165 | %33 | 10 + 10 | 0,14 (anlamlı değil) |
| Sensör (sensör açık kalma süresi) | 314 sn | 4 sn | %99 | 10 + 10 | 0,0002 |

Beş sayı özeti (en küçük, Q1, medyan, Q3, en büyük; mAh):

| Koku | Kokulu | Temiz |
|---|---|---|
| WakeLock | 0,281 · 0,371 · 0,451 · 0,469 · 0,505 | 0,068 · 0,095 · 0,113 · 0,124 · 0,136 |
| Konum | 4,790 · 4,803 · 4,815 · 4,828 · 4,920 | 0,523 · 0,551 · 0,563 · 0,583 · 0,588 |
| Sensör (mAh) | 0,230 · 0,237 · 0,248 · 0,697 · 1,080 | 0,159 · 0,161 · 0,165 · 0,651 · 0,858 |

Kutu grafikleri (kutu: Q1–Q3, çizgi: medyan, çizgi uçları: Q1 ve Q3 çevresinde 1,5 × çeyrekler açıklığı içindeki turlar, noktalar: bunun dışındaki turlar):

![Üç kokunun kutu grafiği](../measure/sonuc/kutu_hepsi.png)

![WakeLock](../measure/sonuc/kutu_wakelock.png)
![Konum](../measure/sonuc/kutu_location.png)
![Sensör](../measure/sonuc/kutu_sensor.png)

**"Fark" sütunu şöyle okunur:** temiz sürümün tüketimi, kokulu sürüme göre ne kadar az
(`(kokulu − temiz) / kokulu`). Örneğin konumda %88, temiz sürüm kokulunun yaklaşık sekizde biri
kadar harcıyor demektir. Aynı veriyi tersinden söylemek de mümkündür (sensörde kokulu sürüm
temizden %50 fazla harcıyor); raporda tek bir yönde yazılmalı.

**Okuma:**
- WakeLock ve konumda iki sürüm hiç örtüşmüyor: en iyi kokulu tur bile en kötü temiz turdan
  yüksek (WakeLock 0,281 > 0,136; konum 4,79 > 0,588). Fark tesadüf değildir (p ≈ 0,0002).
- Konumda kokulu sürüm GPS'i bekleme süresince açık tutuyor (medyan ≈ 309 sn); temiz sürüm
  30 sn sonra kapatıyor (≈ 30 sn). Pil farkı bu süre farkıyla uyumlu.
- WakeLock'ta kokulu sürümün ölçümleri turdan tura daha çok oynuyor (0,28–0,51 mAh); temiz sürümde
  ölçümler daha tutarlı.
- **Sensörde koku açıkça ölçüldü, pil farkı belirsiz kaldı.** Servis durdurulduktan sonra kokulu
  sürümde ivmeölçer 5 dakikanın tamamı boyunca uygulamanın hesabına yazıldı (medyan 314 sn),
  temiz sürümde yalnızca Başlat–Durdur arası (4 sn); 10 turun 10'unda aynı yönde (p = 0,0002).
  Toplam tahmini güçte medyan farkı %33 (0,247 ↔ 0,165 mAh) ama anlamlı değil (p = 0,14): her iki
  sürümde de bazı turlar 0,6–1,1 mAh çıktı (kokulu 3, temiz 4 tur). Bu yüksek turlar sürümle ilgili
  görünmüyor; telefonun arka plandaki başka işleri muhtemel neden, ama doğrulanmadı. Bu turlar
  analizden **çıkarılmadı**.
## Sınırlılıklar

Raporda açıkça yazılmalıdır:

1. **Tahmini enerji, ölçülmüş enerji değil.** mAh değerleri `batterystats`'ın güç modelinden
   geliyor; güç ölçer cihazla alınmış değil. Mutlak değerlerden çok sürümler arası göreli fark
   güvenilirdir.
2. **Tek telefon.** WakeLock ve konum tek cihazda (Galaxy A51) ölçüldü; farklı model ve Android
   sürümleri farklı sonuç verebilir. Sensör ayrı bir telefonda ölçüldü, bu yüzden sensör sonucu
   diğer ikisiyle mutlak değer olarak karşılaştırılamaz.
3. **Örnek uygulamalar yapay.** Kokulu sürümler kaynağı sürekli açık tutuyor ve temiz sürümler tek
   bir kaynağı tek bir yerde bırakıyor. Gerçek uygulamalarda fark genelde daha küçük olur.
4. **Kısa senaryo.** 300 sn ekran kapalı bekleme. Daha uzun sürede fark büyür; bu ölçüm
   uzun kullanımı değil, kısa bir pencereyi gösterir.
5. **Temiz sürüm de bir miktar harcıyor.** Temiz sürüm kaynağı hemen değil, 10 sn (WakeLock) ve
   30 sn (konum) sonra bırakıyor; bu yüzden temiz sürümde de sıfır olmayan bir tüketim görülür.
6. **`wakelock_s` sütunu güvenilmez.** `batterystats`'ın wake lock süresi sayacı aynı sürümde
   turdan tura tutarsız çıktı (32–60 sn aralığında). Bu yüzden WakeLock ve konumda karşılaştırma
   yalnızca mAh ile yapıldı. Sensörde ise `sensor_s` (sensör açık kalma süresi) sızıntının doğrudan
   kanıtı olarak mAh'ın yanında ayrıca raporlandı.
7. **Sensör ve Android arka plan kısıtı.** Yeni Android sürümleri servis durunca uygulamayı
   dondurup sensör erişimini kesebiliyor; bu, sensör sızıntısının pil etkisini azaltır
   (`docs/olcum-sensor-ilk.md`). Tekrarlı ölçüm bunu destekliyor: sensör süresi çok farklı, pil farkı
   küçük ve gürültülü. Samsung'un `blamed realtime` süresi sensör süresini bazı turlarda yarıya
   indiriyor (157 ↔ 314 sn); sonucu değiştirmiyor.
8. **Geçersiz tur.** Konum ölçümünde kablosuz adb bağlantısı koptuğu için bir kokulu tur
   (tekrar 10, GPS süresi 595 sn, 9,16 mAh) bekleme süresinden uzun çalıştı. Bu tur analizden
   çıkarıldı (`measure/veri/gecersiz_turlar.csv`) ve aynı koşulda yeniden ölçüldü (4,80 mAh,
   309 sn).
9. **Rastgele sıra, ama sabit tohum.** WakeLock ve konumda tur sırası tekrarlanabilirlik için sabit
   tohumla (22) üretildi; sensörde sıra `Get-Random` ile üretildi ve dosyada saklandı.
10. **Sensörde kontrol grubu yapılmadı** (servis açık bırakılan senaryo). İki sürümün aynı çıkıp
    çıkmadığı bu ölçümde doğrulanmadı.
11. **Ölçüm aracı Android sürümüne bağlı.** Android 14+ telefonlarda `dumpsys package` çıktısı
    `userId=` yerine `appId=` yazar; araç ikisini de tanır (Meral'in düzeltmesi).

## Yeniden üretme

```bash
pip install -r measure/requirements.txt
python3 measure/tekrarli.py --uygulama wakelock --tekrar 10    # her uygulama için ~2,5 saat
python3 measure/tekrarli.py --uygulama konum    --tekrar 10
python3 measure/tekrarli.py --uygulama sensor   --tekrar 10    # ivmeölçeri çalışan telefonla
python3 measure/analiz.py                                       # measure/sonuc/ klasörüne yazar
```
