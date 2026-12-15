# Ortak veri biçimi: analiz sonucu (sürüm 1.0)

Analiz motoru (`engine/`) bir projeyi taradığında sonucu bu biçimde bir JSON olarak verir. Site (`web/`, `server/`) yalnızca bu biçimi okur. Motorun içi değişse de bu biçim korunursa site etkilenmez.

- Örnek: [`sample-result.json`](sample-result.json)
- Kesin tanım (JSON Schema): [`result.schema.json`](result.schema.json)
- Denetim testi: `engine/tests/test_schema.py` (her pull request'te GitHub Actions'ta çalışır)

Karar: K1 ve K2, 15 Aralık 2026.

## Üst düzey alanlar

| Alan | Tür | Açıklama |
|---|---|---|
| `schema_version` | metin | Şu an `"1.0"`. Biçim değişince artar. |
| `analysis_id` | metin | Analizin kimliği. |
| `project` | metin | Proje adı. |
| `created_at` | metin | Analiz zamanı, ISO 8601 ve saat dilimiyle: `2026-12-14T23:12:00+03:00` |
| `engine_version` | metin | Motorun sürümü, örn. `0.1.0`. |
| `files_scanned` | tam sayı | Taranan Java/Kotlin dosyası sayısı. |
| `duration_ms` | tam sayı | Analizin süresi (milisaniye). |
| `findings` | liste | Bulgular. Bulgu yoksa `[]`. |
| `errors` | liste | Okunamayan dosyalar. Hata yoksa `[]`. |

Bütün alanlar zorunludur. Tanımda olmayan bir alan eklenemez.

## Bulgu (`findings` öğesi)

| Alan | Değerler | Açıklama |
|---|---|---|
| `id` | `f1`, `f2`, … | Analiz içinde sıra numarası. Geri bildirim ve düzeltme sayfası bu kimliği kullanır. |
| `smell` | `wakelock`, `location`, `sensor` | Koku türü. Sitede Türkçe adı gösterilir: WakeLock, Konum, Sensör. |
| `rule_id` | örn. `WakeLockNotReleased` | Bulguyu üreten kural sınıfının adı (Strategy). |
| `severity` | `high`, `medium`, `low` | Önem. Sitede: Yüksek, Orta, Düşük. |
| `status` | `confirmed`, `suspicious` | `suspicious`: bilinçli olabilecek kullanım (navigasyon, adım sayar) ya da kapatmanın başka bir sınıfta olma ihtimali. Sitede "Şüpheli" etiketi ve "yok say" seçeneği gösterilir. |
| `file` | metin | Proje köküne göre yol, `/` ile ayrılır, `.java` veya `.kt` ile biter. `C:\…`, `/` ile başlayan yol ve `..` kullanılamaz. |
| `language` | `java`, `kotlin` | Dosya uzantısıyla uyumlu olmalı. |
| `line` | tam sayı ≥ 1 | Sorunun başladığı satır. |
| `end_line` | tam sayı ≥ `line` | Sorunun bittiği satır. Tek satırsa `line` ile aynı. |
| `message` | metin | Kullanıcıya gösterilen Türkçe açıklama. |
| `before` | metin | Sorunlu kod. Satırlar `\n` ile ayrılır, girinti korunur. |
| `after` | metin veya `null` | Önerilen kod. Düzeltme yoksa `null`. |
| `fix` | nesne veya `null` | `{ "start_line": …, "end_line": … }`: düzeltme uygulanınca değişecek satırlar. Düzeltme yoksa `null`. |

## Düzeltme nasıl uygulanır (Command: apply / undo)

- **apply:** Dosyada `fix.start_line` ile `fix.end_line` arasındaki satırlar silinir, yerine `after` konur.
- **undo:** Eklenen `after` satırları silinir, yerine `before` geri konur.
- Bu yüzden düzeltmesi olan bir bulguda `before`, tam olarak `fix.start_line`–`fix.end_line` arasındaki satırların metnidir. Satır sayısı aralıkla aynı olmalıdır.
- Bulgu satırları (`line`–`end_line`) `fix` aralığının içinde kalır. Genelde ikisi aynıdır. Düzeltmenin bulgudan daha geniş bir bölgeyi değiştirmesi gerekirse `fix` aralığı geniş tutulur.
- Düzeltmesi olmayan bulguda `before`, `line`–`end_line` arasındaki satırlardır. `after` ve `fix` ikisi birlikte `null` olur. Sitede "Düzeltmeyi gör" düğmesi gösterilmez.

## Hata kaydı (`errors` öğesi)

| Alan | Açıklama |
|---|---|
| `file` | Okunamayan dosyanın yolu. |
| `message` | Neden okunamadığı (Türkçe). |

## Kurallar

1. **Satır numaraları 1'den başlar.** tree-sitter satırları 0'dan sayar (`start_point.row`). Motor her zaman `+1` ekler.
2. Yollar her işletim sisteminde `/` ile yazılır.
3. Kodun çevresindeki satırlar gönderilmez; yalnızca `before` ve `after`.
4. Ölçüm (pil) sonuçları bu JSON'a girmez. Onlar K3'ün CSV ve grafiklerinden gelir.
5. Biçim yalnızca pull request ile değişir. K1 ve K2'nin onayı gerekir, `schema_version` artırılır, bu belge, şema ve örnek dosya aynı PR'da güncellenir.

## Sitede gösterim

| Değer | Etiket | Renk |
|---|---|---|
| `high` | Yüksek | turuncu-kırmızı |
| `medium` | Orta | sarı |
| `low` | Düşük | gri |
| `suspicious` | Şüpheli | gri-sarı etiket, "yok say" seçeneği |
