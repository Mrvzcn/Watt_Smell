# WattSmell – Tasarımdan koda devir notu

Bu klasör, WattSmell web arayüzünün tasarım kaynaklarını içerir. Amaç: bu tasarımı React ile birebir koda dökmek.

## `design/` klasörü nedir?

- Her `*.dc.html` dosyası bir ekrandır. Bir tasarım aracının kendi biçimindedir; **doğrudan çalıştırılmaz, referans olarak okunur**.
  - `<sc-for list="{{items}}" as="item">` → `items.map(...)`
  - `<sc-if value="{{cond}}">` → `{cond && ...}`
  - `{{x}}` → dosyanın altındaki `renderVals()` fonksiyonunun döndürdüğü değer
  - `<dc-import name="Sidebar" active="dashboard">` → `<Sidebar active="dashboard" />`
  - Alttaki `class Component extends DCLogic` → ekranın durumu (state) ve davranışı; React `useState` ile yeniden yazılır.
  - `onClick="{{fn}}"` → React `onClick={fn}`
- Stiller satır içi (inline) yazılmıştır. Kodda Tailwind sınıflarına veya ortak bileşenlere çevrilmeli; renk ve ölçüler aynen korunmalı.
- `grain.png`: arka plan gren dokusu. Tasarımda `/_blob/7a73e292be5a0ced030957eb104ca039` olarak geçen adres bu dosyadır → `web/public/grain.png`.
- `canvas.json`: ekranların listesi ve başlıkları.

## Ekranlar ve davranışlar

| Dosya | Rota | Öncelik | Davranış |
|---|---|---|---|
| Splash.dc.html | `/` (ilk açılış) | P0 | "WattSmell" yazısı ~2,8 sn'de aşağıdan yukarı dolar (clip-path), %0→%100 sayaç ve çubuk; bitince 0,5 sn bekler, solarak `/login`'e yönlendirir. `prefers-reduced-motion` açıksa animasyonsuz. |
| Login.dc.html | `/login` | P0 | Giriş / Kayıt sekmeleri. Kayıtta ad soyad + şifre tekrar. Yeni hesap her zaman `user` rolüyle açılır. Sol panelde nokta deseni, gren, kayan ışık, süzülen parçacıklar, taranan kod animasyonu. |
| Sidebar.dc.html | ortak bileşen | P0 | Koyu yan menü, aktif öğe vurgulu. Admin Paneli yalnızca `admin` rolüne görünmeli. Telefonda üstte durur. |
| Main.dc.html | `/dashboard` | P0 | İstatistik kartları, koku dağılımı (animasyonlu çubuklar), son ölçüm, son analizler tablosu. |
| Projects.dc.html | `/projects` | P0 | Proje kartları, Tümü / GitHub / Zip filtresi. |
| NewAnalysis.dc.html | `/analyses/new` | P0 | Zip yükleme veya GitHub adresi; koku seçimi; başlatınca adım adım ilerleme (dosya alındı → güvenlik → ayrıştırma → kurallar → hazır). |
| Results.dc.html | `/analyses/:id` | P0 | Koku filtresi, her uyarıda dosya:satır, mesaj, kod satırı, 👍/👎 geri bildirim, "Düzeltmeyi gör". "Analizi değerlendir" → 5 yıldızlı memnuniyet penceresi + yorum + teşekkür animasyonu. |
| Fix.dc.html | `/analyses/:id/fix/:findingId` | P0 | Önce/sonra yan yana kod; Uygula / Geri al; düzeltilmiş dosyayı indir. |
| Measurements.dc.html | `/measurements` | P1 | Kutu grafiği (kokulu vs temiz), medyan fark, Mann-Whitney p, sonuç tablosu, CSV indir. Site ölçüm yapmaz, hazır sonuçları gösterir. |
| History.dc.html | `/history` | P1 | Sürümlere göre koku sayısı, PDF rapor oluşturma, tüm analizler tablosu. |
| Admin.dc.html | `/admin` | P1 | Kullanıcılar ve roller, kural isabeti (geri bildirimden), son yorumlar. Ekip yönetimi burada. |

Raporlar ve Ayarlar menüde var ama ekranı yok (P1 / P2).
Ekranlardaki sayılar örnek veridir.

## Görsel dil

- Yazı tipleri (Google Fonts): **Space Grotesk 700** başlıklar, **Inter 400–700** gövde, **JetBrains Mono** kod.
- Renkler:
  - Zemin `#F4F6F3`, kart `#FFFFFF`, kart kenarı `#E3E8E2`, ayraç `#EEF1ED`
  - Metin `#0F1A14`, ikincil metin `#5B6660`, orta ton `#33403A`
  - Ana yeşil `#0F7A4A` (hover `#0A5C37`), açık yeşil zemin `#E3F4EA`
  - Vurgu limon `#B8F04A`, koyu panel `#0F1A14`, açılış zemini `#0A120E`
  - Uyarı yüksek: metin `#9A2F05` / zemin `#FDE7DC` / çizgi `#D9480F`
  - Uyarı orta: metin `#7A4A00` / zemin `#FFF1D6` / çizgi `#E8A33D`
- Köşeler: kart 16px, düğme ve input 12px, küçük rozet 6px.
- Animasyonlar: içerik açılırken aşağıdan yukarı belirme (`fu`), çubuklar soldan / alttan dolma, kartlarda hover'da 3px yükselme. Hepsi `prefers-reduced-motion` ile kapanır.
- Arka plan (`.bgfx`, ana içerik alanında): gren dokusu + sağ üstten solan ızgara/nokta deseni (40 sn'de kayar) + sağ üstte 22 sn'de süzülen yeşil ışık. CSS'i `design/Main.dc.html` içindeki `<helmet><style>` bloğundadır; aynen alınmalı.

## Hedef teknoloji

- `web/`: React + Vite + TypeScript, Tailwind CSS, React Router. Grafikler için hafif bir kütüphane (Recharts) ya da tasarımdaki gibi düz div/SVG.
- `server/`: FastAPI, PostgreSQL, SQLAlchemy + Alembic, JWT ile giriş, şifreler hash'lenir, roller `user` / `admin`.
- Site ilk aşamada `docs/sample-result.json` içindeki sahte veriyle çalışır; analiz motoru sonra bağlanır.

## Ortak analiz sonucu biçimi (öneri)

```json
{
  "analysis_id": "a_123",
  "project": "FitTracker",
  "created_at": "2026-12-14T23:12:00+03:00",
  "files_scanned": 84,
  "findings": [
    {
      "id": "f_1",
      "smell": "WakeLock",
      "severity": "high",
      "file": "app/src/main/java/com/ornek/SyncService.kt",
      "line": 42,
      "message": "wakeLock.acquire() çağrılıyor ama hiçbir yolda release() çağrılmıyor.",
      "before": "wakeLock.acquire()\nsyncData()",
      "after": "wakeLock.acquire(10 * 60 * 1000L)\ntry {\n    syncData()\n} finally {\n    if (wakeLock.isHeld) wakeLock.release()\n}"
    }
  ]
}
```

`smell`: `WakeLock` | `Location` | `Sensor` (ekip belgesindeki adlar). `severity`: `high` | `medium` | `suspicious`. `suspicious` = kesin hata değil, bilinçli kullanım olabilir (navigasyon, adım sayar); site "Şüpheli" diye gösterir ve kullanıcı yok sayabilir. Yok sayma ve geri bildirim `finding.id`'ye bağlanır, motorun JSON'una girmez.
