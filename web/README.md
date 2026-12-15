# WattSmell · Web arayüzü

React + Vite + TypeScript + Tailwind CSS + React Router. Tasarım kaynağı: `../docs/design/` (önce `HANDOFF.md`).

## Çalıştırma

```bash
cd web
npm install
npm run dev        # http://localhost:5173
npm test           # birim + ekran testleri (Vitest)
npm run typecheck  # TypeScript denetimi
npm run lint       # oxlint
npm run build      # dist/ klasörüne üretim çıktısı
```

Node 22.22 veya üstü gerekir (testler için şart; Node 24 LTS önerilir).

### Giriş (şimdilik sahte)

Sunucu yokken her e-posta + en az 8 karakterlik şifre kabul edilir.

- `merve@ornek.edu.tr` veya `admin` ile başlayan bir e-posta → **Admin** rolü (Admin Paneli menüde görünür)
- Diğer e-postalar ve yeni kayıtlar → **Kullanıcı** rolü

## Klasör yapısı

```
src/
  api/          WattSmellApi arayüzü + örnek veriyle çalışan mockApi
  auth/         Oturum (AuthContext) ve rota korumaları (RequireAuth, RequireRole)
  components/   Yan menü, ortak düğme/kart/rozet/sekme bileşenleri, pencere, bildirim
  domain/       Ortak veri tipleri (types.ts) ve koku bilgileri (smells.ts)
  hooks/        useAsync, usePrefersReducedMotion
  lib/          Satır farkı (diff), tarih/sayı biçimleri, yükleme ön kontrolü
  pages/        Her ekran bir dosya
  index.css     Tasarım belirteçleri (renk, yazı tipi) ve tüm animasyonlar
```

## Ekranlar

| Rota | Ekran |
|---|---|
| `/` | Açılış animasyonu → `/login` |
| `/login` | Giriş / Kayıt |
| `/dashboard` | Dashboard |
| `/projects` | Projelerim |
| `/analyses/new` | Yeni Analiz |
| `/analyses/:id` | Analiz Sonuçları |
| `/analyses/:id/fix/:findingId` | Otomatik Düzeltme |
| `/measurements` | Enerji Ölçümleri |
| `/history` | Analiz Geçmişi (Raporlar da şimdilik buraya gider) |
| `/admin` | Admin Paneli (yalnızca admin) |
| `/settings` | Ayarlar (P2, “yakında” sayfası) |

## Sunucuya bağlama (Görev 21)

Ekranlar veriyi yalnızca `src/api/types.ts` içindeki `WattSmellApi` arayüzünden alır.
Sunucu hazır olunca bu arayüzü `fetch` ile uygulayan bir `httpApi` yazıp `src/api/index.ts`
içinde `createMockApi()` yerine onu seçmek yeterli; ekranlarda değişiklik gerekmez.
Sunucu adresi `.env` dosyasında `VITE_API_URL` olarak tutulur (`.env.example`'a bakın, `.env` depoya girmez).

Analiz sonucunun biçimi `../docs/sample-result.json` ile aynıdır ve site bu dosyayı doğrudan okur.
Arayüz, `before` parçasının hangi satırdan başladığını kaynağı açan çağrıya (`acquire(`,
`requestLocationUpdates(`, `registerListener(`) bakarak `line` alanından hesaplar.
İsteğe bağlı `duration_ms` alanı (analiz süresi) gelirse sonuç ekranında gösterilir.

## Bilinen sınırlar (örnek veri aşaması)

- Rol denetimi arayüzde yalnızca görünürlük içindir; asıl yetki denetimi sunucuda yapılmalı.
- Zip boyutu ve GitHub adresi istemcide ön kontrolden geçer; asıl güvenlik kontrolü (boyut, `../` yolları) sunucuda yapılmalı.
- PDF rapor, şifre sıfırlama, GitHub ile giriş, kullanıcı daveti sunucu bağlanınca açılacak; şimdilik bilgi mesajı gösterir.
- “Dosyayı indir” şimdilik yalnızca düzeltilmiş kod parçasını indirir; sunucu tüm dosyayı döndürecek.
- Ölçüm sayfasındaki sayılar örnektir; Kişi 3'ün CSV sonuçları gelince `getMeasurements` bunlarla doldurulur.
