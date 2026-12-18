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
| POST | `/api/analizler` | Form alanı: `dosya` (.zip en fazla 50 MB, ya da .java/.kt en fazla 1 MB). Proje adı dosya adından alınır |
| POST | `/api/analizler/github` | JSON: `{"url": "https://github.com/kullanici/depo", "dal": "main"}`. Proje adı depo adıdır |

Cevap: ortak veri biçiminde (`docs/veri-bicimi.md`) analiz sonucu.
Hata kodları: `400` yanlış uzantı, boş dosya, kötü zip ya da geçersiz GitHub adresi (`detail` alanında Türkçe açıklama), `413` dosya çok büyük.

## Testler

```
pytest server/tests
```

## Sonraki görevler

- Görev 21: web arayüzünün örnek verisini bu sunucuya bağlamak
