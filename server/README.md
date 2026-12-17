# WattSmell sunucusu (FastAPI)

Web arayüzünden gelen kod dosyasını analiz motoruna (`engine/`) verir ve sonucu
ortak veri biçiminde (`docs/veri-bicimi.md`) JSON olarak döndürür.

**Yüklenen kod hiçbir zaman derlenmez veya çalıştırılmaz.** Dosya geçici bir klasöre
yazılır, motor tarafından metin olarak okunur ve analiz bitince silinir.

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
| POST | `/api/analizler` | Form alanı: `dosya` (.java/.kt, en fazla 1 MB). Proje adı dosya adından alınır. Cevap: ortak veri biçiminde analiz sonucu |

Hata kodları: `400` yanlış uzantı ya da boş dosya, `413` dosya çok büyük.

## Testler

```
pytest server/tests
```

## Sonraki görevler

- Görev 18: zip yükleme, boyut sınırı, zip içeriği kontrolü, GitHub adresinden indirme
- Görev 21: web arayüzünün örnek verisini bu sunucuya bağlamak
