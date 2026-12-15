# WattSmell

Android uygulamalarında pili boşa harcayan kodu (enerji kokularını: WakeLock, konum, sensör) bulan, düzeltme öneren ve etkisini ölçen araç. Üç kişilik ekip, 12 haftalık proje.

## Klasörler

- `engine/` – analiz motoru (Python, tree-sitter). Her koku ayrı sınıf (Strategy), düzeltme/geri alma (Command).
- `web/` – React + Vite + TypeScript + Tailwind arayüzü.
- `server/` – FastAPI, PostgreSQL, SQLAlchemy + Alembic, JWT.
- `apps/` – kokulu ve temiz örnek Android uygulamaları.
- `measure/` – ölçüm betikleri (adb, batterystats, UI Automator), EnerjiMeter arayüzü (Adapter).
- `docs/` – rapor, literatür, `sample-result.json`.
- `docs/design/` – arayüz tasarım kaynakları. Önce `docs/design/HANDOFF.md` dosyasını oku.

## Kurallar

- **Yüklenen kullanıcı kodu sunucuda asla derlenmez veya çalıştırılmaz.** Yalnızca okunur. Zip içinde klasör dışına yazma (`../`) engellenir, boyut sınırı vardır.
- Motor ile site arasındaki veri biçimi `docs/sample-result.json`'dadır. Değiştirmek için ekipte anlaşın.
- Arayüz metinleri Türkçe.
- Tasarımdaki renk, yazı tipi ve ölçüleri koru; yeni ekranlar aynı görsel dili kullanır.
- Animasyonlar `prefers-reduced-motion` açıkken kapanır.
- Gizli bilgiler (`.env`, veritabanı adresi, JWT anahtarı) depoya girmez.
- Her değişiklik kendi dalında yapılır, ana dala pull request ile girer; testler GitHub Actions'ta geçmeli.

## Komutlar

Web arayüzü (`web/` içinde):

- `npm install` · `npm run dev` · `npm test` · `npm run typecheck` · `npm run lint` · `npm run build`

Sunucu (`server/`) kurulduktan sonra `uvicorn ...` ve test komutları buraya eklenecek.
