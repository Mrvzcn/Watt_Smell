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

- `merve@ornek.edu.tr` veya `admin` ile başlayan bir e-posta → **Admin** rolü (Dashboard sistem genel bakışı olur; menüde Kullanıcılar ve Geri Bildirimler görünür)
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
| `/login` | Giriş / Kayıt (Şifremi unuttum dahil) |
| `/reset-password?token=` | E-postadaki bağlantıyla açılan yeni şifre sayfası |
| `/dashboard` | Dashboard (admin için sistem genel bakışı) |
| `/projects` | Projelerim |
| `/analyses/new` | Yeni Analiz |
| `/analyses/:id` | Analiz Sonuçları |
| `/analyses/:id/fix/:findingId` | Otomatik Düzeltme |
| `/measurements` | Enerji Ölçümleri |
| `/history` | Analiz Geçmişi (Raporlar da şimdilik buraya gider) |
| `/users` | Kullanıcılar (yalnızca admin): rol, devre dışı bırakma |
| `/feedback` | Geri Bildirimler (yalnızca admin): oylar, yanlış nedenleri, değerlendirmeler |

## Sunucuya bağlama (Görev 21, veritabanı ve giriş)

Ekranlar veriyi yalnızca `src/api/types.ts` içindeki `WattSmellApi` arayüzünden alır.
`src/api/httpApi.ts` bu arayüzü `fetch` ile gerçek sunucuya (`../server/`) bağlar.

```
copy .env.example .env      # sonra .env içinde: VITE_API_URL=http://localhost:8000
```

- `VITE_API_URL` doluysa: **giriş / kayıt**, Dashboard, Projelerim, Analiz Geçmişi, geri bildirim ("Neden yanlış?" dahil) ve puanlama, admin sayfaları, analiz başlatma (zip / GitHub), sonuç, yok sayma, düzelt / geri al ve
  **düzeltilmiş dosyanın tamamını indirme** sunucuda yapılır. Sunucu önce çalıştırılmalı (`../server/README.md`).
- Girişte sunucunun verdiği token `src/auth/session.ts` ile tarayıcıda saklanır ve her isteğe
  `Authorization` başlığıyla eklenir. Sunucu token'ı reddederse (`401`) kullanıcı çıkış yapmış olur.
- Boşsa (ya da `.env` yoksa): her şey `mockApi` örnek verisiyle çalışır; sunucu gerekmez.
- Ölçümler her iki durumda da şimdilik örnek veridir; sunucuya taşınacak. Ölçümler sayfasında "Örnek veri" rozeti bu yüzden hep görünür.
- `.env` değişince `npm run dev` yeniden başlatılmalıdır.

Analiz sonucunun biçimi `../docs/sample-result.json` ile aynıdır ve site bu dosyayı doğrudan okur.
Arayüz, `before` parçasının hangi satırdan başladığını kaynağı açan çağrıya (`acquire(`,
`requestLocationUpdates(`, `registerListener(`) bakarak `line` alanından hesaplar.
İsteğe bağlı `duration_ms` alanı (analiz süresi) gelirse sonuç ekranında gösterilir.

## Bilinen sınırlar (örnek veri aşaması)

- Rol denetimi arayüzde yalnızca görünürlük içindir; asıl yetki denetimi sunucudadır (`server/yetki.py`).
- Örnek veriyle (sunucusuz) çalışırken giriş sahtedir: her şifre kabul edilir, `admin` ile başlayan e-postalar admin olur.
- Zip boyutu ve GitHub adresi istemcide ön kontrolden geçer; asıl güvenlik kontrolü sunucuda yapılır (Görev 18).
- PDF rapor (Analiz Sonuçları ve Analiz Geçmişi) sunucuda üretilir; örnek veri modunda bilgi mesajı gösterir.
- “Dosyayı indir” örnek veride yalnızca düzeltilmiş parçayı indirir; sunucuya bağlıyken dosyanın tamamı iner.
- Sunucu analizleri şimdilik bellekte tutar: sunucu yeniden başlayınca eski analiz adresleri “bulunamadı” der.
- Ölçüm sayfasındaki sayılar örnektir; Kişi 3'ün CSV sonuçları gelince `getMeasurements` bunlarla doldurulur.
