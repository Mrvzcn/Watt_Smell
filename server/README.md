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
alembic -c server/alembic.ini upgrade head     # veritabanı tablolarını oluşturur / günceller
uvicorn server.main:app --reload
```

Deneme sayfası: http://127.0.0.1:8000/docs. Kilitli endpoint'leri denemek için önce
`/api/hesap/kayit` ya da `/api/hesap/giris` ile token alın, sağ üstteki **Authorize** düğmesine yapıştırın.

## Ayarlar (`ayarlar.py`, `.env.example`)

Ayarlar ortam değişkenlerinden ya da `server/.env` dosyasından okunur. **`.env` depoya girmez.**
Hiçbiri zorunlu değildir; `.env` yoksa geliştirme için şu varsayılanlar kullanılır:

| Ayar | Varsayılan | Yayında |
|---|---|---|
| `VERITABANI_URL` | `server/wattsmell.db` (SQLite dosyası, depoya girmez) | `postgresql+psycopg://kullanici:sifre@sunucu:5432/wattsmell` |
| `JWT_GIZLI_ANAHTAR` | Her açılışta rastgele (yeniden başlayınca tekrar giriş gerekir) | Uzun, rastgele, gizli bir değer (zorunlu) |
| `JWT_GECERLILIK_DAKIKA` | 1440 (1 gün) | |
| `CORS_ADRESLERI` | `http://localhost:5173,http://127.0.0.1:5173` | Sitenin adresi |

Kod SQLAlchemy ile yazıldığı için SQLite ile PostgreSQL arasında geçiş yalnızca `VERITABANI_URL` değişikliğidir.

## Veritabanı (`veritabani.py`, `migrations/`)

Üç tablo var: `kullanicilar`, `projeler` ve `analizler`. Her analiz onu yapan kullanıcıya ve bir
projeye bağlıdır; aynı adla (zip adı / depo adı) yapılan analizler aynı projede toplanır.
Listeler ve pano büyük sonuç JSON'unu okumaz; analiz kaydedilirken tutulan özet sayıları kullanır (`ozet.py`).
Projenin "açık koku" sayısı ve pano sayıları her projenin **en son** analizine göre hesaplanır.
Tablolar Alembic migration'larıyla oluşturulur. Bir model değişince:

```
alembic -c server/alembic.ini revision --autogenerate -m "ne değişti"   # yeni migration üretir
alembic -c server/alembic.ini upgrade head                              # uygular
```

Üretilen dosya `server/migrations/versions/` altına gelir; kontrol edip modelle birlikte commit'lenir.
CI, migration'ların modellerle uyumlu olduğunu `alembic check` ile denetler.

## Giriş ve yetki (`hesap.py`, `yetki.py`, `yonetim.py`)

- Şifreler Argon2 ile özetlenerek saklanır; şifrenin kendisi hiçbir yerde tutulmaz.
- Giriş başarılıysa sunucu imzalı bir JWT verir. Web arayüzü bunu her istekte
  `Authorization: Bearer <token>` başlığıyla gönderir. Analiz endpoint'lerinin hepsi giriş ister (`401`).
- Her kullanıcı yalnızca kendi analizlerini görür; başkasının analizi `404` döner. Admin hepsini görebilir.
- Rol token'dan değil veritabanından okunur; rol değişikliği hemen geçerli olur.
- Kayıt olan herkes `user` rolündedir. İlk admin komut satırından verilir (hesap önce siteden açılmalı):

```
python -m server.yonetim admin-yap ornek@eposta.com
python -m server.yonetim kullanici-yap ornek@eposta.com    # admin yetkisini geri al
```

## Uç noktalar

| Yöntem | Adres | Açıklama |
|---|---|---|
| GET | `/api/saglik` | Sunucu ayakta mı? (giriş gerektirmez) |
| POST | `/api/hesap/kayit` | JSON: `{"ad", "eposta", "sifre"}` (şifre en az 8 karakter). `201`: `{"token", "kullanici": {"id", "ad", "eposta", "rol"}}` |
| POST | `/api/hesap/giris` | JSON: `{"eposta", "sifre"}`. Cevap kayıttaki gibi |
| GET | `/api/hesap/ben` | Token'ın sahibi olan kullanıcı |
| POST | `/api/analizler` | Form: `dosya` (.zip en fazla 50 MB, ya da .java/.kt en fazla 1 MB), `kokular` (isteğe bağlı, tekrarlanabilir: wakelock / location / sensor). Proje adı dosya adından alınır |
| POST | `/api/analizler/github` | JSON: `{"url": "https://github.com/kullanici/depo", "dal": "main", "kokular": ["wakelock"]}`. Proje adı depo adıdır |
| GET | `/api/projeler` | Kullanıcının projeleri (Projelerim): analiz sayısı, açık koku, diller, son analiz |
| GET | `/api/analizler?proje=ad` | Kullanıcının analizleri, en yeni başta (Analiz Geçmişi). `proje` isteğe bağlı |
| GET | `/api/pano` | Dashboard: sayılar, koku dağılımı, son 5 analiz |
| GET | `/api/analizler/son` | Kullanıcının en son analizinin kimliği: `{"analysis_id": "a_..."}` ya da `null` |
| GET | `/api/analizler/{id}` | Kayıtlı analiz sonucu |
| POST / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/duzeltme` | Düzeltmeyi uygula / geri al (motordaki Command kalıbı). `204` |
| GET | `/api/analizler/{id}/uyarilar/{uyari}/duzeltilmis-dosya` | Düzeltmesi uygulanmış dosyanın tamamı (indirme) |
| GET | `/api/analizler/{id}/yok-sayilanlar` | Yok sayılan uyarıların kimlikleri |
| PUT / DELETE | `/api/analizler/{id}/uyarilar/{uyari}/yok-say` | Uyarıyı yok say / geri al. `204` |

`/api/saglik` ve `/api/hesap/kayit`, `/api/hesap/giris` dışındaki tüm uç noktalar giriş ister.
Analiz cevabı ortak veri biçimindedir (`docs/veri-bicimi.md`); `analysis_id` sunucu tarafından
benzersiz verilir.

**Saklama (`depo.py`):** Analizler Repository kalıbıyla `AnalizDeposu` üzerinden, `VeritabaniDeposu`
ile veritabanında saklanır; sunucu yeniden başlasa da kalır. Yüklenen kodun yalnızca uyarı çıkan
dosyalarının metni saklanır (düzeltilmiş dosyayı indirmek için).
Hata kodları (`detail` alanında Türkçe açıklama): `400` yanlış uzantı, boş dosya, kötü zip, geçersiz GitHub adresi ya da düzeltmesi olmayan uyarı; `401` giriş yapılmamış, yanlış şifre ya da süresi dolmuş token; `403` devre dışı hesap ya da admin yetkisi yok; `404` analiz / uyarı bulunamadı; `409` düzeltme dosyaya uygulanamadı ya da e-posta zaten kayıtlı; `413` dosya çok büyük; `422` geçersiz form bilgisi.

## Testler

```
pytest server/tests
```

Testler geçici bir SQLite veritabanı kullanır; geliştirme veritabanına dokunmaz (`tests/conftest.py`).

## Sonraki görevler

- Geri bildirim ("Doğru mu?") ve analiz puanlamasını kaydetmek
- Admin paneli: kullanıcı listesi, rol değiştirme (`yetki.admin_gerekli`)
- Yayına alma (Görev 27): PostgreSQL ve `JWT_GIZLI_ANAHTAR` ortam değişkeni olarak verilir
