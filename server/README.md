# WattSmell sunucusu (FastAPI)

Web arayüzünden gelen kodu (tek dosya, zip ya da GitHub deposu) analiz motoruna (`engine/`) verir ve sonucu
ortak veri biçiminde (`docs/veri-bicimi.md`) JSON olarak döndürür.

**Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz.** Dosyalar geçici bir klasöre
yazılır, motor tarafından metin olarak okunur ve analiz bitince silinir.

## Güvenlik (Görev 18, `guvenlik.py` ve `github.py`)

- Zip en fazla 50 MB; açılınca toplam en fazla 200 MB, tek dosya en fazla 5 MB, en fazla 50.000 girdi (zip bombası)
- `../` ya da mutlak yol içeren girdi varsa zip tamamen reddedilir (Zip Slip)
- Sembolik bağlantılar atlanır; zip'ten yalnızca `.java` ve `.kt` dosyaları çıkarılır
- GitHub için yalnızca `https://github.com/<kullanıcı>/<depo>` kabul edilir; indirme her zaman
  `codeload.github.com` adresinden, yönlendirme izlenmeden yapılır (başka siteye/iç ağa istek atılamaz)

## Kurulum ve çalıştırma (depo kökünden)

```
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r server/requirements.txt
uvicorn server.main:app --reload
```

Deneme sayfası: http://127.0.0.1:8000/docs

## Uç noktalar

| Yöntem | Adres | Açıklama |
|---|---|---|
| GET | `/api/saglik` | Sunucu ayakta mı? |
| POST | `/api/analizler` | Form: `dosya` (.zip en fazla 50 MB, ya da .java/.kt en fazla 1 MB), `kokular` (isteğe bağlı, tekrarlanabilir: wakelock / location / sensor). Proje adı dosya adından alınır |
| POST | `/api/analizler/github` | JSON: `{"url": "https://github.com/kullanici/depo", "dal": "main", "kokular": ["wakelock"]}`. Proje adı depo adıdır |
| GET | `/api/analizler/son` | En son analizin kimliği: `{"analysis_id": "a_..."}` ya da `null` |
| GET | `/api/analizler/{id}` | Kayıtlı analiz sonucu |
| POST / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/duzeltme` | Düzeltmeyi uygula / geri al (motordaki Command kalıbı). `204` |
| GET | `/api/analizler/{id}/uyarilar/{uyari}/duzeltilmis-dosya` | Düzeltmesi uygulanmış dosyanın tamamı (indirme) |
| GET | `/api/analizler/{id}/yok-sayilanlar` | Yok sayılan uyarıların kimlikleri |
| PUT / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/yok-say` | Uyarıyı yok say / geri al. `204` |

Analiz cevabı ortak veri biçimindedir (`docs/veri-bicimi.md`); `analysis_id` sunucu tarafından
benzersiz verilir.

**Saklama (Görev 21, `depo.py`):** Analizler Repository kalıbıyla `AnalizDeposu` üzerinden saklanır.
Şimdilik `BellekDeposu` kullanılır: son 100 analiz ve yalnızca uyarı çıkan dosyaların metni bellekte
tutulur, **sunucu yeniden başlayınca silinir.** Veritabanı görevinde aynı metotları SQLAlchemy ile
gerçekleyen bir sınıf yazılıp `main.py` içindeki `depo = ...` satırı değiştirilecek.
Hata kodları (`detail` alanında Türkçe açıklama): `400` yanlış uzantı, boş dosya, kötü zip, geçersiz GitHub adresi ya da düzeltmesi olmayan uyarı; `404` analiz / uyarı bulunamadı; `409` düzeltme dosyaya uygulanamadı; `413` dosya çok büyük.

## Testler

```
pytest server/tests
```

## Sonraki görevler

- Veritabanı ve giriş: `BellekDeposu` yerine PostgreSQL, kullanıcılar ve JWT
