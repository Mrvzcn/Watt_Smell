# WattSmell

Android uygulamalarında pili boşa harcayan kodu (enerji kokularını: WakeLock, konum, sensör) bulan, düzeltme öneren ve etkisini ölçen araç. Üç kişilik ekip, 12 haftalık proje.

## Klasörler

- `engine/` – analiz motoru (Python, tree-sitter). Her koku ayrı sınıf (Strategy), düzeltme/geri alma (Command).
- `web/` – React + Vite + TypeScript + Tailwind arayüzü.
- `server/` – FastAPI, PostgreSQL, SQLAlchemy + Alembic, JWT.
- `apps/` – kokulu ve temiz örnek Android uygulamaları.
- `measure/` – ölçüm betikleri (adb, batterystats, UI Automator), EnerjiMeter arayüzü (Adapter).
- `docs/` – rapor, literatür, ortak veri biçimi (`veri-bicimi.md`, `result.schema.json`, `sample-result.json`).
- `docs/design/` – arayüz tasarım kaynakları. Önce `docs/design/HANDOFF.md` dosyasını oku.

## Kurallar

- **Yüklenen kullanıcı kodu sunucuda asla derlenmez veya çalıştırılmaz.** Yalnızca okunur. Zip içinde klasör dışına yazma (`../`) engellenir, boyut sınırı vardır.
- Motor ile site arasındaki veri biçimi `docs/veri-bicimi.md` (sürüm 1.0) ve `docs/result.schema.json`'dadır. Yalnızca PR ile, K1 + K2 onayıyla değişir; `schema_version` artırılır, belge + şema + örnek + `web/src/domain/types.ts` aynı PR'da güncellenir.
- Arayüz metinleri Türkçe.
- Tasarımdaki renk, yazı tipi ve ölçüleri koru; yeni ekranlar aynı görsel dili kullanır.
- Animasyonlar `prefers-reduced-motion` açıkken kapanır.
- Gizli bilgiler (`.env`, veritabanı adresi, JWT anahtarı) depoya girmez.
- Her değişiklik kendi dalında yapılır, ana dala pull request ile girer; testler GitHub Actions'ta geçmeli.

## Komutlar

Web arayüzü (`web/` içinde):

- `npm install` · `npm run dev` · `npm test` · `npm run typecheck` · `npm run lint` · `npm run build`

Motor (`engine/`, Python): `pip install -r engine/requirements.txt` · `pytest engine/tests` (şema testi: `engine/tests/test_schema.py`)

Sunucu (`server/`, depo kökünden): `pip install -r server/requirements.txt` · `alembic -c server/alembic.ini upgrade head` · `uvicorn server.main:app --reload` (deneme sayfası: http://127.0.0.1:8000/docs) · `pytest server/tests`
